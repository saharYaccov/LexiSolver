"""Create deterministic PNG/SVG figures without plotting-library dependencies."""
from __future__ import annotations

import csv
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "results/tables"
OUT = ROOT / "results/figures"
OUT.mkdir(parents=True, exist_ok=True)

def font(size: int, bold: bool = False):
    candidates = (["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/HelveticaNeue.ttc"] if bold else ["/System/Library/Fonts/Supplemental/Arial.ttf", "/System/Library/Fonts/HelveticaNeue.ttc"])
    for path in candidates:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()

with (TABLES / "question_scores.csv").open(encoding="utf-8-sig", newline="") as f:
    details = list(csv.DictReader(f))
with (TABLES / "model_metrics.csv").open(encoding="utf-8-sig", newline="") as f:
    metrics = list(csv.DictReader(f))
models = [m["model"] for m in metrics]
display_names = {
    "Meta AI Muse Spark 1.3 (run 1)": "Meta AI run 1",
    "Meta AI Muse Spark 1.3 (run 2)": "Meta AI run 2",
    "DeepSeek (no thinking; partial transcript)": "DeepSeek no-think (partial)",
}
ids = [f"Q{i:02d}" for i in range(1, 21)]
matrix = {m: {r["id"]: r["exact_formal_solution"] == "True" for r in details if r["model"] == m} for m in models}
GREEN, RED, NAVY, WHITE, GRID = "#258b61", "#d65b5b", "#18324d", "#ffffff", "#e7edf3"

# Exact-solution heatmap, with a clear binary legend and one green/red cell per pair.
left, top, cw, ch = 285, 130, 66, 64
W, H = left + len(ids)*cw + 80, top + len(models)*ch + 100
im = Image.new("RGB", (W, H), WHITE); d = ImageDraw.Draw(im)
d.text((left, 28), "Exact formal solution by question and model", font=font(32, True), fill=NAVY)
d.text((left, 78), "Same 20 prompts for all evaluated systems | green = complete valid output | red = incomplete or invalid", font=font(18), fill="#526276")
for j, qid in enumerate(ids):
    x = left + j * cw + cw // 2
    bbox = d.textbbox((0, 0), qid, font=font(15, True)); d.text((x-(bbox[2]-bbox[0])/2, top-28), qid, font=font(15, True), fill=NAVY)
for i, model in enumerate(models):
    y = top + i * ch
    label=display_names.get(model,model)
    bbox = d.textbbox((0,0), label, font=font(18, True)); d.text((left-18-(bbox[2]-bbox[0]), y+17), label, font=font(18, True), fill=NAVY)
    for j, qid in enumerate(ids):
        x = left + j*cw
        color = GREEN if matrix[model][qid] else RED
        d.rounded_rectangle((x+2,y+2,x+cw-2,y+ch-2), radius=8, fill=color)
        mark = "OK" if matrix[model][qid] else "NO"
        mb = d.textbbox((0,0), mark, font=font(20,True)); d.text((x+(cw-(mb[2]-mb[0]))/2,y+(ch-(mb[3]-mb[1]))/2-3),mark,font=font(20,True),fill=WHITE)
legend_y = top + len(models)*ch + 20
d.rounded_rectangle((left,legend_y,left+24,legend_y+24),radius=4,fill=GREEN); d.text((left+34,legend_y+2),"Complete solution",font=font(16),fill=NAVY)
d.rounded_rectangle((left+260,legend_y,left+284,legend_y+24),radius=4,fill=RED); d.text((left+294,legend_y+2),"Not a complete valid solution",font=font(16),fill=NAVY)
im.save(OUT/"heatmap_exact_solutions.png")

svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', '<rect width="100%" height="100%" fill="#fff"/>', f'<text x="{left}" y="55" font-family="Arial,sans-serif" font-size="32" font-weight="bold" fill="{NAVY}">Exact formal solution by question and model</text>', f'<text x="{left}" y="98" font-family="Arial,sans-serif" font-size="18" fill="#526276">Same 20 prompts for all evaluated systems | green = complete valid output | red = incomplete or invalid</text>']
for j,qid in enumerate(ids): svg.append(f'<text x="{left+j*cw+cw/2}" y="{top-10}" text-anchor="middle" font-family="Arial,sans-serif" font-size="15" font-weight="bold" fill="{NAVY}">{qid}</text>')
for i,model in enumerate(models):
    y=top+i*ch
    label=display_names.get(model,model)
    svg.append(f'<text x="{left-18}" y="{y+39}" text-anchor="end" font-family="Arial,sans-serif" font-size="18" font-weight="bold" fill="{NAVY}">{label}</text>')
    for j,qid in enumerate(ids):
        color=GREEN if matrix[model][qid] else RED; mark='OK' if matrix[model][qid] else 'NO'; x=left+j*cw
        svg.append(f'<rect x="{x+2}" y="{y+2}" width="{cw-4}" height="{ch-4}" rx="8" fill="{color}"/>')
        svg.append(f'<text x="{x+cw/2}" y="{y+42}" text-anchor="middle" font-family="Arial,sans-serif" font-size="24" font-weight="bold" fill="#fff">{mark}</text>')
ly=top+len(models)*ch+44
svg += [f'<rect x="{left}" y="{ly-20}" width="24" height="24" rx="4" fill="{GREEN}"/>',f'<text x="{left+34}" y="{ly}" font-family="Arial,sans-serif" font-size="16" fill="{NAVY}">Complete solution</text>',f'<rect x="{left+260}" y="{ly-20}" width="24" height="24" rx="4" fill="{RED}"/>',f'<text x="{left+294}" y="{ly}" font-family="Arial,sans-serif" font-size="16" fill="{NAVY}">Not a complete valid solution</text>','</svg>']
(OUT/"heatmap_exact_solutions.svg").write_text("\n".join(svg),encoding="utf-8")

def vertical_bars(filename: str, title: str, vals: list[float], labels: list[str], ylabel: str):
    W,H=1100,650; im=Image.new("RGB",(W,H),WHITE); d=ImageDraw.Draw(im)
    l,r,t,b=100,40,105,150; plotw=W-l-r; ploth=H-t-b
    d.text((l,t-68),title,font=font(26,True),fill=NAVY)
    for tick in range(0,101,20):
        y=t+ploth-(tick/100)*ploth; d.line((l,y,W-r,y),fill=GRID,width=2); d.text((l-48,y-10),str(tick),font=font(15),fill="#526276")
    d.text((22,t+ploth/2),ylabel,font=font(16),fill="#526276")
    colors=["#395a9b","#49a078","#e6a342","#ce6a66","#7c66a8","#2a9d8f","#b85c38","#526d82","#ba8b32","#8d566b"]
    gap=plotw/(len(vals)*2); bw=gap*0.88
    for i,(v,label) in enumerate(zip(vals,labels)):
        x=l+gap*(2*i+1)-bw/2; y=t+ploth-v/100*ploth
        d.rounded_rectangle((x,y,x+bw,t+ploth),radius=7,fill=colors[i])
        s=f"{v:.0f}%"; bb=d.textbbox((0,0),s,font=font(18,True)); d.text((x+(bw-(bb[2]-bb[0]))/2,y-30),s,font=font(18,True),fill=NAVY)
        words=label.split("\n"); yy=t+ploth+20
        for line in words:
            bb=d.textbbox((0,0),line,font=font(15)); d.text((x+(bw-(bb[2]-bb[0]))/2,yy),line,font=font(15),fill=NAVY); yy+=20
    im.save(OUT/filename)

acc=[float(m["exact_solution_accuracy_percent"]) for m in metrics]
short_names={
    "LexiSolver":"LexiSolver", "Gemini":"Gemini",
    "Meta AI Muse Spark 1.3 (run 1)":"Meta AI\nrun 1",
    "Claude Sonnet 5.6":"Claude",
    "Meta AI Muse Spark 1.3 (run 2)":"Meta AI\nrun 2",
    "DeepSeek (no thinking; partial transcript)":"DeepSeek\nno-think*",
    "Perplexity":"Perplexity", "DeepSeek (DeepThink)":"DeepSeek\nDeepThink",
    "GLM 5.3 Flash (Vibe)":"GLM Vibe", "Grok":"Grok",
}
vertical_bars("model_accuracy_overview.png","Exact formal solution accuracy on 20 shared prompts",acc,[short_names[m] for m in models],"Accuracy (%)")

# Mean system accuracy by constraint-count slice. The heatmap retains per-model detail.
W,H=1100,650; im=Image.new("RGB",(W,H),WHITE); d=ImageDraw.Draw(im); l,r,t,b=95,40,105,120; pw=W-l-r; ph=H-t-b
d.text((l,t-68),"Mean formal exact accuracy by constraint count",font=font(26,True),fill=NAVY)
for tick in range(0,101,20):
    y=t+ph-tick/100*ph; d.line((l,y,W-r,y),fill=GRID,width=2); d.text((l-45,y-10),str(tick),font=font(15),fill="#526276")
groups=[1,2,3,4,5]
for gi,c in enumerate(groups):
    qids=[f"Q{i:02d}" for i in range(1,21) if (1 if i<=5 else 2 if i<=10 else 3 if i<=15 else 4 if i<=18 else 5)==c]
    v=100*sum(matrix[model][q] for model in models for q in qids)/(len(models)*len(qids))
    slot=pw/len(groups); bw=slot*.48; x=l+gi*slot+(slot-bw)/2; y=t+ph-v/100*ph
    d.rounded_rectangle((x,y,x+bw,t+ph),radius=7,fill="#398b72")
    lab=f"{v:.1f}%"; bb=d.textbbox((0,0),lab,font=font(17,True)); d.text((x+(bw-(bb[2]-bb[0]))/2,y-28),lab,font=font(17,True),fill=NAVY)
    label=f"{c} constraint(s)\n(n={len(qids)})"; bb=d.multiline_textbbox((0,0),label,font=font(15),align="center"); d.multiline_text((l+gi*slot+(slot-(bb[2]-bb[0]))/2,t+ph+22),label,font=font(15),fill=NAVY,align="center",spacing=3)
im.save(OUT/"accuracy_by_constraints.png")

with (TABLES / "heatmap_matrix.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["model",*ids])
    for model in models: w.writerow([model,*["CORRECT" if matrix[model][q] else "ERROR_OR_INCOMPLETE" for q in ids]])
print("Wrote two summary charts and PNG/SVG heatmaps")
