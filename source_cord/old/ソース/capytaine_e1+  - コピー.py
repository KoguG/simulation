import capytaine as cpt 
import numpy as np
import time
import sys
import os
import matplotlib.pyplot as plt
from openpyxl import Workbook, load_workbook
from datetime import datetime
from capytaine.post_pro import impedance
from capytaine.post_pro import rao as compute_rao # 関数名と変数の衝突を回避

cpt.set_logging('INFO')

mesh_path = sys.argv[1]
model_name = os.path.splitext(os.path.basename(mesh_path))[0]
mesh = cpt.load_mesh(mesh_path)

start_time = time.time()

zw = float(sys.argv[2])          # 縁まで60.62 [mm] or 59.62 [mm]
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
gm = (model_gm - zwm)
print(f"重心位置G_new：{G_new}\n")
print(f"重心位置gm：{gm}\n")
print(f"重心位置model_gm：{model_gm}\n")
print(f"重心位置：modelgm-zwm{model_gm-zwm}\n")

mesh.translate((0.0, 0.0, -zwm))

# 1. まずは自由度(dofs)を設定せずに、ただの物体としてFloatingBodyを作る
body_raw = cpt.FloatingBody(mesh=mesh, center_of_mass=(0, 0, (model_gm - zwm)))

# 2. 先に水面より上のメッシュを綺麗にカットし、水面下の確定したメッシュを作る
body_immersed = body_raw.immersed_part()

# ================== 【追加】不規則周波数対策 ==================
# 水面(z=0)に、架空の共振を抑え込むための「フタ」を自動生成する
lid_mesh = body_immersed.mesh.generate_lid()
# ==============================================================

# 3. フタ(lid_mesh)を被せて、完全な状態のFloatingBodyを定義
body = cpt.FloatingBody(
    mesh=body_immersed.mesh,
    lid_mesh=lid_mesh,           # ← ここにフタを追加！
    dofs=cpt.rigid_body_dofs(rotation_center=(0, 0, gm)),
    center_of_mass=(0, 0, (model_gm - zwm))
)

# Heave以外の自由度を削除（1自由度のみにしてnanエラー回避＆超高速化）
for dof in ["Surge", "Sway", "Roll", "Pitch", "Yaw"]:
    if dof in body.dofs:
        del body.dofs[dof]


# 4. 質量を設定して、静力学計算を行う
body.mass = model_mm + ballast_mm
hydrostatics = body.compute_hydrostatics(rho=1000.0)
print(hydrostatics["hydrostatic_stiffness"])
print(hydrostatics["inertia_matrix"])

# 回折問題と放射問題の定義
diffraction_problem = [cpt.DiffractionProblem(body=body,  wave_direction=np.pi/2, 
                                              omega=omega_val) for omega_val in omega]

all_radiation_problems = [cpt.RadiationProblem(body=body, radiating_dof="Heave", 
                                                 omega=omega_val)
                                                 for omega_val in omega]

solver = cpt.BEMSolver()
diffraction_result = solver.solve_all(diffraction_problem)
all_radiation_results = solver.solve_all(all_radiation_problems)

from itertools import chain
results = list(chain(diffraction_result, all_radiation_results))

dataset = cpt.assemble_dataset(results)


#==================RAO===================
Zi = impedance(dataset)
rao_data = compute_rao(dataset)

# Heave方向のRAOを抽出
rao_heave = np.abs(rao_data.sel(radiating_dof="Heave")).squeeze()

print("\n=== Heave方向のRAO値 ===\nRAO[-]\n")
for fi, rao_val in zip(f, rao_heave.values):
    print(f"{float(rao_val.item()):.6f}")

end_time = time.time()
elapsed_time = end_time - start_time

hours, rem = divmod(elapsed_time, 3600)
minutes, seconds = divmod(rem, 60)


# ==================== 保存パス・ファイル名の処理 ====================
timestamp = datetime.now().strftime("%H%M%S")
folder_name = datetime.now().strftime("%Y%m%d")

# 保存先パスを前回の成功ログに合わせて設定
base_path = r"C:\Users\kogur\simulation\Scripts\results"

folder_path = os.path.join(base_path, folder_name)
if not os.path.exists(folder_path):
    os.makedirs(folder_path)

filename1 = f"capytaine_{model_name}_zw{zw}_i{i}_{timestamp}.png"
file1 = os.path.join(folder_path, filename1)

filename2 = f"capytaine-RAO_{model_name}_zw{zw}_i{i}_{timestamp}.xlsx"
file2 = os.path.join(folder_path, filename2)
# ============================================================================

plt.figure()
plt.plot(f, rao_heave, label="|RAO| in Heave")
plt.xlabel("Frequency [Hz]")
plt.ylabel("RAO [-]")
plt.title("Heave RAO")
plt.grid(True)
plt.legend()
plt.savefig(file1)
plt.close()

print(f"\n計算時間: {int(hours)}時間 {int(minutes)}分 {int(seconds)}秒\n")


#================== Excel出力処理 ===================
try:
    wb = load_workbook(file2)
    ws = wb.active
except FileNotFoundError:
    wb = Workbook()
    ws = wb.active

start_row = 2   # 開始行
start_col = 2   # 開始列

for i_f, val in enumerate(f):
    ws.cell(row=start_row + i_f, column=1, value=float(val))

col = start_col
while True:
    if ws.cell(row=start_row, column=col).value is None:
        break
    col += 1  

header = f"{model_name}, zw={zw}, i={i}"
ws.cell(row=1, column=col, value=header)

for i_r, val in enumerate(rao_heave.values.flat):
    ws.cell(row=start_row + i_r, column=col, value=float(val.item()))

wb.save(file2)
print(f"結果を {file2} に保存しました。")