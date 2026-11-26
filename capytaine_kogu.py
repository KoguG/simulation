# 最初に "C:\Users\kogur\simulation\Scripts\Activate.ps1"をターミナルで入力
# mesh_pathで解析したい3Dmodelのパスを入力
import subprocess, sys
import time
from pathlib import Path
import numpy as np
start_time2 = time.time()

# zw_a = i * nk + zw
n = 4     # ループ回数を入力
nk = 5    # 何mm刻みか

#モデルの取り込み
mesh_path = r"C:\Users\kogur\simulation\Scripts\reference_model\ブイ280ara.STL"

# 質量
    #縁200:1115
#model_m = 585
    #縁240:1212
#model_m = 593
    #縁280:1321
model_m = 699

# 重心
    #縁200:85.32
#model_g = 85.32
    #縁240:85.09
#model_g = 85.09
    #縁280:84.94
model_g = 84.94

ballast_g = -65         #おもりの重心
ballast_m = 530         #おもりの重量

# ===================================================================================
# mesh_path
zw = 92              # 底面から縁までの高さ ex) 72.00 [mm]

datan = 30          # 出力するグラフの細かさ（Hz軸
fe = 2               # 計算する周波数条件の一番高周波数の値 [Hz]
fs = 0.5             # 計算する周波数条件の一番低周波数の値 [Hz]



for i in range(n):
    
    ia = i + 1

# 喫水位置一定
    zw_a1 = zw
# 喫水位置変化
    #zw_a1 = (i - 0) * nk + zw
# モデル質量のみ
    #m1a = m1
# entyu用
    #m1a = (1e3 * zw_a1 * 1e-3 * (35 * 1e-3)**2 * np.pi - m1 * 1e-3) * 1e3
# 質量変化
    #m1b = model_m1 + ((i-4) * 50)
# 重心
    #model_g1a = model_g1 + (i - 2) * nk 


    print(f"=== program1で{ia} 回目の実行 (zw={zw_a1}mm) ===\n")
    subprocess.run([sys.executable, str(Path(__file__).with_name("capytaine_261118.py")), mesh_path, str(zw_a1), str(datan), str(fe), str(fs), str(i), str(model_g),
                    str(model_m), str(ballast_m), str(ballast_g)], check=True)

end_time2 = time.time()
elapsed_time2 = end_time2 - start_time2
hours2, rem2 = divmod(elapsed_time2, 3600)
minutes2, seconds2 = divmod(rem2, 60)

print(f"\n全体の計算時間: {int(hours2)}時間 {int(minutes2)}分 {int(seconds2)}秒\n")

print("\n計算終了\n")