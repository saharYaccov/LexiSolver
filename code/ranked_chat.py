"""Rank answers with independent structural and Wikidata category checks."""
from functools import lru_cache
from pathlib import Path
import json
import re
import sqlite3
import time
import urllib.parse
import urllib.request
import urllib.error
from chat_models import _request, _matches, _load_model, _value
from self_learning import load_validated, remember_validated
from semantic_retrieval import candidates_for_category

# Conservative target mapping. Unsupported categories require manual review.
TARGETS = {
    "domain_animals": {"Q729"},
    "domain_plants": {"Q756"},
    "domain_food_fruit": {"Q3314483"},
}
API = "https://www.wikidata.org/w/api.php"

def _api(**params):
    params.update(format="json", maxlag=5)
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent":
        "HebrewConstraintResearch/1.0 (academic lexical verification)"})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=30) as response:
                data = json.load(response)
            if "error" in data: raise RuntimeError(str(data["error"]))
            time.sleep(0.5)
            return data
        except Exception as exc:
            if attempt == 5: raise
            delay = int(exc.headers.get("Retry-After", 0)) if isinstance(exc, urllib.error.HTTPError) else 0
            time.sleep(max(delay, 2 ** (attempt + 1)))

def _ids(entity, prop):
    out = []
    for claim in entity.get("claims", {}).get(prop, []):
        if claim.get("rank") == "deprecated": continue
        value = claim.get("mainsnak", {}).get("datavalue", {}).get("value", {})
        if isinstance(value, dict) and "id" in value: out.append(value["id"])
    return out

class WikidataVerifier:
    def __init__(self, cache_path):
        self.db = sqlite3.connect(cache_path)
        self.db.execute("CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, value TEXT, ts REAL)")
        self.errors = []
    def close(self): self.db.close()
    def fetch(self, key, fn):
        row = self.db.execute("SELECT value,ts FROM cache WHERE key=?", (key,)).fetchone()
        if row and time.time()-row[1] < 7*86400:
            return json.loads(row[0])
        value = fn()
        self.db.execute("INSERT OR REPLACE INTO cache VALUES (?,?,?)",
                        (key, json.dumps(value, ensure_ascii=False), time.time()))
        self.db.commit()
        return value
    def entities(self, ids):
        if not ids: return {}
        ids = sorted(set(ids))
        # Cache individual entities to reuse taxonomy paths between questions.
        result, missing = {}, []
        for q in ids:
            row = self.db.execute("SELECT value,ts FROM cache WHERE key=?", ("entity:"+q,)).fetchone()
            if row and time.time()-row[1] < 7*86400:
                result[q] = json.loads(row[0])
            else: missing.append(q)
        for i in range(0, len(missing), 40):
            batch = missing[i:i+40]
            data = _api(action="wbgetentities", ids="|".join(batch), props="claims").get("entities", {})
            for q in batch:
                entity = data.get(q, {})
                result[q] = entity
                self.fetch("entity:"+q, lambda e=entity: e)
        return result
    def verify(self, words, category, max_depth=18):
        targets = TARGETS.get(category)
        if not targets: return {}
        roots = {}
        for i in range(0, len(words), 40):
            batch = words[i:i+40]
            def lookup(batch=batch):
                params = dict(action="query", titles="|".join(batch), redirects=1,
                    prop="pageprops", ppprop="wikibase_item|disambiguation",
                    format="json", formatversion=2)
                url = "https://he.wikipedia.org/w/api.php?" + urllib.parse.urlencode(params)
                req = urllib.request.Request(url, headers={"User-Agent":
                    "HebrewConstraintResearch/1.0 (academic lexical verification)"})
                with urllib.request.urlopen(req, timeout=30) as response:
                    query = json.load(response)["query"]
                redirects = {r["from"]:r["to"] for r in
                    query.get("normalized", []) + query.get("redirects", [])}
                pages = {p["title"]:p for p in query.get("pages", [])
                         if p.get("ns")==0 and "disambiguation" not in p.get("pageprops", {})}
                mapping = {}
                for word in batch:
                    title, seen = word, set()
                    while title in redirects and title not in seen:
                        seen.add(title); title = redirects[title]
                    q = pages.get(title, {}).get("pageprops", {}).get("wikibase_item")
                    if q: mapping[word] = q
                return mapping
            roots.update(self.fetch("wiki_titles:"+json.dumps(batch, ensure_ascii=False), lookup))
        return _walk_paths(self, roots, targets, max_depth, {})

def _walk_paths(verifier, roots, targets, max_depth, found):
    frontier = [(w, [q]) for w, q in roots.items() if w not in found]
    visited = {(w, q) for w, q in roots.items()}
    for _ in range(max_depth):
        if not frontier: break
        if len(visited) > 5000: break
        entities = verifier.entities([p[-1] for _, p in frontier])
        nxt = []
        for word, path in frontier:
            if word in found: continue
            entity = entities.get(path[-1], {})
            # Prefer biological parent taxon when present, avoiding unrelated
            # instance-of branches for species and genera.
            props = ("P171",) if _ids(entity, "P171") else (("P31", "P279") if len(path)==1 else ("P279",))
            for prop in props:
                for q in _ids(entities.get(path[-1], {}), prop):
                    if (word, q) in visited: continue
                    visited.add((word, q))
                    newpath = path + [prop, q]
                    if q in targets:
                        found[word] = {"entity": path[0], "path": newpath,
                                       "source": "https://www.wikidata.org/wiki/"+path[0]}
                        break
                    nxt.append((word, newpath))
                if word in found: break
        frontier = nxt
    return found

def explicit_operator(clause):
    """Conservative rules for the supported Hebrew forms."""
    if re.search(r"אסור|לא\s+(?:תכיל|יכיל|מכילה|יכילו)|ללא", clause): return "not_contains"
    if re.search(r"מתחיל|תתחיל|הראשונה|פותחת|הפותחת", clause): return "starts_with"
    if re.search(r"מסתיי|תסתיי|האחרונה|מסיימת|המסיימת|נגמר", clause): return "ends_with"
    if re.search(r"לפחות|מינימום|לכל הפחות|לא פחות", clause): return "length_ge"
    if re.search(r"לכל היותר|מקסימום|לא יותר|עד\s+\d", clause): return "length_le"
    if re.search(r"בדיוק|שווה|באורך", clause): return "length_eq"
    if re.search(r"מכיל|תכיל|להכיל|כולל|תכלול|מופיע|מופיעה", clause): return "contains"
    raise ValueError("לא ניתן לאמת באופן עצמאי את האילוץ: " + clause)

def value_for(clause, op):
    if op.startswith("length_"):
        vals = re.findall(r"\d+", clause)
        if len(vals)!=1 or int(vals[0])<1: raise ValueError("נדרש ערך אורך יחיד.")
        return int(vals[0])
    vals = re.findall(r"(?:האות|באות|אות)\s+([א-ת])(?![א-ת])", clause)
    if len(vals)!=1: raise ValueError("נדרשת אות עברית אחת בכל אילוץ.")
    return vals[0]

def ranked_answer(question, code_dir, run_name, model_name, max_candidates=40):
    code_dir = Path(code_dir).resolve()
    dbpath = code_dir.parent / "data" / "lexicon.sqlite"
    checkpoint = code_dir / "runs" / run_name / model_name / "transformer_parser.pt"
    model = _load_model(str(checkpoint))
    with sqlite3.connect(dbpath.as_uri()+"?mode=ro", uri=True) as conn:
        cats = dict(conn.execute("SELECT id,label FROM categories"))
        count, cat, clauses = _request(question, cats)
        candidates = conn.execute(
            "SELECT DISTINCT w.display,w.normalized FROM words w JOIN evidence e ON w.id=e.word_id "
            "WHERE e.category=? AND e.relation='project_label'", (cat,)).fetchall()
    memory_path = code_dir.parent / "data" / "validated_answer_memory.sqlite"
    remembered = load_validated(memory_path, cat)
    omw_path = code_dir.parent / "data" / "omw_hebrew_wordnet.tab"
    semantic_hints = candidates_for_category(omw_path, cat) if omw_path.is_file() else []
    candidate_map = {norm: (display, norm) for display, norm in candidates}
    for display, norm, _ in remembered:
        candidate_map.setdefault(norm, (display, norm))
    for item in semantic_hints:
        candidate_map.setdefault(item["normalized"], (item["word"], item["normalized"]))
    candidates = sorted(candidate_map.values(), key=lambda row: row[1])
    remembered_evidence = {display: evidence for display, norm, evidence in remembered}
    if cat not in TARGETS:
        return {"status":"UNVERIFIED_CATEGORY", "words":[], "reason":"אין מיפוי אימות חיצוני לקטגוריה זו."}
    constraints, predictions = [], []
    for clause in clauses:
        op = explicit_operator(clause)
        val = value_for(clause, op)
        pred, confidence = model.predict(clause)
        constraints.append((op, val))
        try:
            model_value = _value(clause, pred)
        except ValueError as exc:
            return {"status":"MODEL_PARSE_ERROR", "words":[], "reason":str(exc)}
        predictions.append({"clause":clause, "model_operator":pred, "model_value":model_value,
                            "confidence":confidence, "validated_operator":op, "agreement":pred==op})
    scored = []
    for display, norm in candidates:
        checks = [_matches(norm, op, val) for op, val in constraints]
        model_checks = [_matches(norm, p["model_operator"], p["model_value"]) for p in predictions]
        if all(model_checks):
            scored.append((display, sum(checks), checks))
    # Only fully matching spellings can become answers.
    full = sorted((r for r in scored if r[1]==len(constraints)), key=lambda r:r[0])
    pool = full[:max_candidates]
    verifier = WikidataVerifier(code_dir.parent / "data" / "wikidata_cache.sqlite")
    # Reuse stored proofs for prior answers; newly discovered words are verified
    # through Wikidata before they can enter persistent memory.
    evidence = dict(remembered_evidence)
    checked = []
    try:
        for offset in range(0, len(pool), 8):
            batch = pool[offset:offset+8]
            unseen = [r[0] for r in batch if r[0] not in evidence]
            if unseen:
                evidence.update(verifier.verify(unseen, cat))
            checked.extend(batch)
            if sum(row[0] in evidence for row in pool[:offset+len(batch)]) >= count: break
    except Exception as exc:
        return {"status":"VERIFICATION_UNAVAILABLE", "words":[], "reason":str(exc),
                "interpretation":predictions}
    finally:
        verifier.close()
    pool = checked
    ranked = []
    normalized_by_display = {display: norm for display, norm in candidates}
    remembered_this_call = 0
    for display, _, checks in pool:
        if display not in evidence: continue
        # This reports formal constraint coverage, not a calibrated probability.
        match_percent = 100.0 * sum(checks) / len(checks) if checks else 100.0
        ranked.append({"word":display, "constraint_match_percent":match_percent,
                       "checks":checks, "evidence":evidence[display],
                       "confidence_note":"אחוז התאמה מבנית; ראיית הקטגוריה מוצגת בנפרד"})
        remembered_this_call += int(remember_validated(
            memory_path, cat, display, normalized_by_display[display], evidence[display]))
    ranked.sort(key=lambda r:(-r["constraint_match_percent"], r["word"]))
    return {"status":"VERIFIED" if len(ranked)>=count else "INSUFFICIENT_VERIFIED",
            "requested_count":count, "returned_count":min(count,len(ranked)),
            "category":cats[cat], "interpretation":predictions, "words":ranked[:count],
            "checked_candidates":len(pool), "remembered_candidates":len(remembered),
            "semantic_retrieval_candidates":len(semantic_hints),
            "remembered_this_call":remembered_this_call,
            "scope":"Wikidata path and exact spelling checks; validated results persist for later retrieval"}

def show_ranked(question, code_dir, run_name, model_name):
    try:
        result = ranked_answer(question, code_dir, run_name, model_name)
    except (ValueError, FileNotFoundError) as exc:
        print("בקשת הבהרה:", exc)
        return None
    print("מצב:", result["status"])
    print("מועמדים בזיכרון מאומת:", result.get("remembered_candidates", 0),
          "| נשמרו/עודכנו כעת:", result.get("remembered_this_call", 0))
    for row in result.get("words", []):
        print(f'{row["word"]} ({row["constraint_match_percent"]:.0f}% התאמה לאילוצים) — {row["evidence"]["source"]}')
    if result.get("reason"): print(result["reason"])
    for item in result.get("interpretation", []):
        if not item["agreement"]:
            print("המודל והבדיקה העצמאית חלוקים:", item["clause"])
    return result
