for m in jazz ux; do for w in photo tool entry; do
 /home/claude/bvenv/bin/python blender/walls.py $w $m out/$m > out/log_${w}_$m.txt 2>&1 || echo FAIL $w $m >> out/fails.txt
done; done
/home/claude/bvenv/bin/python blender/walls.py work ux out/ux > out/log_work_ux.txt 2>&1 || echo FAIL work ux >> out/fails.txt
echo DONE > out/done.txt
