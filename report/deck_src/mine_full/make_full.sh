#!/bin/sh
# 사용: sh make_full.sh   -> full.json, full.pptx (검증까지). explain.zip 은 scratchpad/explain_mine 에 풀어 둠
S="C:/Users/seoye/AppData/Local/Temp/claude/s/708465111075/scratchpad"
SK="C:/Users/seoye/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/local-agent-mode-sessions/skills-plugin/3e90c59d-9343-470a-a4b2-ca0d01187cb3/c38cd4ef-a396-46e7-a17e-d9cc320a7fa8/skills/pptx"
cd "$S/deck3" || exit 1
PYTHONIOENCODING=utf-8 uv run --project C:/Users/seoye/Project python full_prep.py "$S/explain_mine" > full_prep_log.txt 2>&1 || { tail full_prep_log.txt; exit 1; }
SKILL="$SK" NODE_PATH="$S/deck/node_modules" node build_full.js "$S/deck3/full.pptx" "C:/Users/seoye/Project/report/fig_mine" "C:/Users/seoye/Project/report/fig2" || exit 1
uv run --no-project python "$S/deck/kowrap.py" "$S/deck3/full.pptx"
cd "$S/pk" && uv run --no-project --with defusedxml --with lxml python office/validate.py "$S/deck3/full.pptx" 2>&1 | tail -3
