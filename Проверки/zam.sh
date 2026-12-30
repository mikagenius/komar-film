S="C:/Users/forpr/AppData/Local/Temp/claude/s/939403817738/scratchpad"; D=$1; shift; mkdir -p "$S/$D"
declare -A R=([temno]="-75 149" [odeyalo]="0 119" [vkl]="0 67" [posle]="0 88" [hlop]="-70 352" [vozduh]="-175 89" [ugol]="-30 309" [uho]="0 158" [glaz]="0 92" [ruka]="0 478")
for x in ${@:-temno odeyalo uho glaz vkl hlop posle ruka vozduh ugol}; do "/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P "$S/dvizh.py" -- $x ${R[$x]} "$S/$D/$x.npz" 2>&1 | grep -E "Error|line |УДАР|мм над кожей"; done; PYTHONUTF8=1 python "$S/ryvki.py" "$S/$D"
