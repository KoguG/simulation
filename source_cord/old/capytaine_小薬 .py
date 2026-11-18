# 最初に  C:\Users\kogu\venv\Scripts\Activate.ps1 をターミナルで入力
# mesh_pathで解析したい3Dmodelのパスを入力
import subprocess
import sys
import time
import numpy as np

start_time2 = time.time()
# zw_a = i * nk + zw
n = 1    # ループ回数を入力
nk = 5    # 何mm刻みか

# Type A(60,90,120,150) : entyu-h60mm.STL
# Type B(60,90,120,150) : ukiwa-h60mm.STL
# Type C(55,75,95,115) : ukiwa2-r55mm.STL
# Type D(0,10,20,30) : futi-r0mm.STL
mesh_path = r"C:\Users\kogur\simulation\Scripts\model\ブイ組立_幅30_重心91.49_重量518g.STL"

# 質量:: 
# oct30:: 170:522, 180:544, 190:567, 200:592, 210:617, 220:644, 240:, 250:, 260:,
# cir30:: 170:512, 180:533, 190:555, 200:578, 210:, 220:, 240:, 250:, 260:,
# hex30:: 170:528, 180:552, 190:577, 200:602, 210:, 220:, 240:, 250:, 260:,
# entyu:: 60:81.67, 70:, 80:, 90:107.55, 100:, 110:, 120:133.44, 130:, 140:, 150:159.23, S
# ukiwa2:: 55:165.25, 65:216.52, 75:274.28, 85:338.4 95:428.83, 105:, 115:592.19, 125:683.3,
# futi:: 0:318, 10:360, 20:406, 30:456
model_m = 518

# 重心::
# oct10:75.10, oct30:82.66, tri30:82.54
# oct30:: 170:87.98, 180:86.83, 190:85.8, 200:84.89, 210:84.09, 220:83.36, 240:82.14, 250:81.62, 260:81.14,
# cir30:: 170:83.94, 180:83.61, 190:83.28, 200:82.96, 210:, 220:, 240:, 250:, 260:,
# hex30:: 170:84.25, 180:83.86, 190:83.49, 200:83.12, 210:, 220:, 240:, 250:, 260:,
# entyu:: 60:30, 70:35, 80:40, 90:45, 100:50, 110:55, 120:60, 130:65, 140:70, 150:75,
# futi:: 0:75, 10:75.68, 20:76.24, 30:76.71
model_g =91.5

# ===================================================================================
# mesh_path
zw = 82          # 底面から縁までの高さ ex) 59.62 [mm]
datan = 40          # 出力する周波数の数
fe = 4              # 計算する周波数条件の一番高周波数の値 [Hz]
fs = 0.5            # 計算する周波数条件の一番低周波数の値 [Hz]
ballast_g = 0
ballast_m = 0

for i in range(n):
    ia = i + 1
    # 喫水位置一定
    #zw_a1 = zw1
    # 喫水位置変化
    zw_a1 = (i - 0) * nk + zw
    # モデル質量のみ
    #m1a = m1
    # entyu用
    #m1a = (1e3 * zw_a1 * 1e-3 * (35 * 1e-3)**2 * np.pi - m1 * 1e-3) * 1e3
    # 質量変化
    #m1b = model_m1 + ((i-4) * 50)
    # 重心
    #model_g1a = model_g1 + (i - 2) * nk 

    print(f"=== program1で{ia} 回目の実行 (zw={zw_a1}mm) ===\n")
    subprocess.run([
        sys.executable, 
        r"C:\Users\kogur\simulation\Scripts\program\ソース\capytaine_e1+  - コピー.py", 
        mesh_path, str(zw_a1), str(datan), str(fe), str(fs), str(i), 
        str(model_g), str(model_m), str(ballast_m), str(ballast_g)
    ])

end_time2 = time.time()
elapsed_time2 = end_time2 - start_time2
hours2, rem2 = divmod(elapsed_time2, 3600)
minutes2, seconds2 = divmod(rem2, 60)

print(f"\n全体の計算時間: {int(hours2)}時間 {int(minutes2)}分 {int(seconds2)}秒\n")
print("\n計算終了\n")