#プログラムを変更したら以下のコードをterminalで実行
#git add .
#git commit -m "変更内容"
#git log --oneline

import capytaine as cpt 
import numpy as np
import time
import sys
import os
import matplotlib.pyplot as plt
from openpyxl import Workbook, load_workbook

cpt.set_logging('INFO')

mesh_path = sys.argv[1]
model_name = os.path.splitext(os.path.basename(mesh_path))[0]

mesh = cpt.load_mesh(mesh_path)

# 1. 軸の向きを直す（必要に応じて回転）
mesh.rotate_x(np.pi / 2)  # 例：Y-upをZ-upにするための回転

start_time = time.time()

zw = float(sys.argv[2])          # 縁まで72.0 [mm] 
datan = int(sys.argv[3])
fe = float(sys.argv[4])
fs = float(sys.argv[5])
f = np.linspace(fs, fe, datan)
i = int(sys.argv[6])

model_g = float(sys.argv[7])             # ブイの重心 oct10:75.10, oct30:82.66, tri30:82.54 [mm]
model_m = float(sys.argv[8])              # ブイの質量 [g]
ballast_m = float(sys.argv[9])             # バラストの重さ [g]
ballast_l = int(sys.argv[10])
rho_water = 1000            # 水の密度 [kg/m^3]
omega = 2 * np.pi * f

zwm = zw * 1e-3
model_gm = model_g * 1e-3
model_mm = model_m * 1e-3
ballast_mm = ballast_m * 1e-3
ballast_gm = (ballast_l/2) * 1e-3

G_new = (model_mm * model_gm + ballast_mm * (1 *ballast_gm)) / (model_mm + ballast_mm)
# gm = G_new - zwm
gm = (model_gm - zwm)
print(f"重心位置G_new：{G_new}\n")
print(f"重心位置gm：{gm}\n")
print(f"重心位置model_gm：{model_gm}\n")
print(f"重心位置：modelgm-zwm{model_gm-zwm}\n") 


# mesh.show()
# ① まず、喫水線の高さ（-zwm）ぶんだけモデル全体を下に移動させる
mesh.translate((0.0, 0.0, -zwm))

# ② 移動させた状態で、水面（z = 0）より下にある部分だけを綺麗に切り出す
mesh = mesh.immersed_part()

body = cpt.FloatingBody(mesh=mesh,dofs=cpt.rigid_body_dofs
                        (rotation_center=(0, 0, gm)),center_of_mass=(0, 0, (model_gm - zwm)))



body.mass = model_mm + ballast_mm
hydrostatics = body.compute_hydrostatics(rho=1000.0)
#print(hydrostatics["disp_volume"])
print(hydrostatics["hydrostatic_stiffness"])
print(hydrostatics["inertia_matrix"])

problem = cpt.RadiationProblem(body=body, radiating_dof="Heave", omega=1.0, water_depth=None, g=9.81, rho=1000)
problem = cpt.RadiationProblem(body=body, radiating_dof="Heave", omega=1.0)
problem = cpt.RadiationProblem(body=body, radiating_dof="Heave", wavelength=60.0)
print(problem.wavenumber)
print(problem.period)
diffraction_problem = [cpt.DiffractionProblem(body=body,  wave_direction=np.pi/2, 
                                              omega=omega_val) for omega_val in omega]


solver = cpt.BEMSolver()
result = solver.solve(problem)
print(result.omega)
print(result.body.name)
print(result.radiating_dof)
print(result.period)
print(result.added_masses)
print(result.radiation_dampings)
diffraction_result = solver.solve_all(diffraction_problem)

all_radiation_problems = [cpt.RadiationProblem(body=body, radiating_dof=dof, 
                                                 omega=omega_val)
                                                 for omega_val in omega for dof in body.dofs]

all_radiation_results = solver.solve_all(all_radiation_problems)

from itertools import chain
results = list(chain(diffraction_result, all_radiation_results)) # 正しい結合（一次元リスト）

dataset = cpt.assemble_dataset(results)


#==================RAO===================
import numpy as np
from capytaine import BEMSolver
from capytaine.post_pro import impedance

solver = BEMSolver()

Zi = impedance(dataset)

from capytaine.post_pro import rao
rao = rao(dataset)
rao_heave = np.abs(rao.sel(radiating_dof="Heave"))

print("\n=== Heave方向のRAO値 ===\nRAO[-]\n")
for fi, rao_val in zip(f, rao_heave.values):
    print(f"{float(rao_val.item()):.6f}")
    # print(f"{fi:.3f}")

end_time = time.time()
elapsed_time = end_time - start_time

# 秒 → 時間・分・秒に変換
hours, rem = divmod(elapsed_time, 3600)
minutes, seconds = divmod(rem, 60)


from datetime import datetime
from datetime import datetime
# 日付に加えて時間（例: 20260606_143022 のような形式）を取得
current_time_str = datetime.now().strftime("%Y%m%d_%H%M%S")
folder_name = datetime.now().strftime("%Y%m%d")

base_path1 = r"C:\Users\kogur\simulation\Scripts\results"
base_path2 = r"C:\Users\kogur\simulation\Scripts\results"

folder_path = os.path.join(base_path1, folder_name)
if not os.path.exists(folder_path):
    os.makedirs(folder_path)

# プレビュー画像の名前やExcelの名前の中に `current_time_str`（日時）を挿入する
filename1 = f"capytaine_{model_name}_{zw}_{model_m}_{i}_{current_time_str}_program1.png"
file1 = os.path.join(folder_path, filename1)

filename2 = f"capytaine-RAO_{model_name}_{current_time_str}_{model_m}_program1.xlsx"
file2 = os.path.join(base_path2, filename2)

import matplotlib.pyplot as plt
plt.figure()
plt.plot(f, rao_heave, label="|RAO| in Heave")
plt.xlabel("Frequency [Hz]")
plt.ylabel("RAO [-]")
plt.title("Heave RAO (from capytaine.post_pro.rao)")
plt.grid(True)
plt.legend()
plt.savefig(file1)
plt.close()

print(f"\n計算時間: {int(hours)}時間 {int(minutes)}分 {int(seconds)}秒\n")


from openpyxl import Workbook, load_workbook

try:
    wb = load_workbook(file2)
    ws = wb.active
except FileNotFoundError:
    wb = Workbook()
    ws = wb.active

start_row = 2   # 開始行（Excelの行番号、例: 2行目から下へ書く）
start_col = 2   # 開始列（Excelの列番号、例: B列 = 2）

for i_f, val in enumerate(f):
    ws.cell(row=start_row + i_f, column=1, value=float(val))
col = start_col
while True:
    if ws.cell(row=start_row, column=col).value is None:
        break
    col += 1  
header = f"{model_name}, zw={zw}, i={i}"
ws.cell(row=1, column=col, value=header)
for i_r, val in enumerate(rao_heave):
    ws.cell(row=start_row + i_r, column=col, value=float(val.item()))
wb.save(file2)

