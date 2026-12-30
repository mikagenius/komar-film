#!/bin/bash
# kd.sh <сцена> "<кадры>" <процент> <картинка>
S="C:/Users/forpr/AppData/Local/Temp/claude/s/939403817738/scratchpad"; cd "C:/Users/forpr/Downloads/Obsidian - 6 vaults 2026-12-26/pov-3d-shorts/Код/komar"; rm -rf "$S/pr/kd_$4"; mkdir -p "$S/pr/kd_$4"
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P kadry.py -- $1 "$S/pr/kd_$4" $3 $2 2>&1 | grep -a -E "ХЛОП|УДАР|Err|line |, в| с$|ключи|mismatch|считает|локоть|укол|Error"
cd "$S"; python list.py pr/$4.jpg ${5:-540} ${6:-4} "pr/kd_$4/*.jpg"
