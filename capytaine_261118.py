#変更後は保存する
#git add .
#git commit -m "変更内容"
#git log --oneline
#git commit --amend -m "直前の保存名変更"

import capytaine as cpt 
import numpy as np
import time
import sys
import os
from pathlib import Path
import matplotlib.pyplot as plt

cpt.set_logging('INFO')

mesh_path = sys.argv[1]
model_name = os.path.splitext(os.path.basename(mesh_path))[0]
mesh = cpt.load_mesh(mesh_path)

# 1. 軸の向きを直す（必要に応じて回転）
mesh.rotate_x(np.pi / 2)  # 例：Y-upをZ-upにするための回転
# 同じ座標の頂点をまとめ、重複する面を1枚だけ残す
mesh.merge_duplicates()
face_keys = np.sort(mesh.faces, axis=1)
_, keep_indices = np.unique(face_keys, axis=0, return_index=True)
mesh = cpt.Mesh(vertices=mesh.vertices, faces=mesh.faces[np.sort(keep_indices)])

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
ballast_g = float(sys.argv[10])  # Chain centre of mass from the buoy bottom [mm]
rho_water = 1000            # 水の密度 [kg/m^3]
omega = 2 * np.pi * f

zwm = zw * 1e-3
model_gm = model_g * 1e-3
model_mm = model_m * 1e-3
ballast_mm = ballast_m * 1e-3
ballast_gm = ballast_g * 1e-3
total_mass = model_mm + ballast_mm
# Treat the hanging chain as a mass moving rigidly with the buoy.
combined_cog = (model_mm * model_gm + ballast_mm * ballast_gm) / total_mass
print(f"Combined centre of mass above the buoy bottom: {combined_cog * 1000:.2f} mm")

# ブイの底を z = -喫水 に移動する（水面は z = 0）
mesh.translate((0.0, 0.0, -zwm - mesh.vertices[:, 2].min()))
center_of_mass = (0.0, 0.0, combined_cog - zwm)

# 水面より下の船体メッシュを取り出す
wet_mesh = mesh.immersed_part()

# 喫水線で囲まれた開口に計算用のふたを作る
lid_mesh = wet_mesh.generate_lid(z=0.0)

body = cpt.FloatingBody(
    mesh=wet_mesh,
    lid_mesh=lid_mesh,
    center_of_mass=center_of_mass,
    mass=total_mass,
)
# #アニメーション処理工程
# from matplotlib.animation import FuncAnimation
# from mpl_toolkits.mplot3d.art3d import Poly3DCollection

# if body.lid_mesh is None or body.lid_mesh.nb_faces == 0:
#     print("Lid mesh has no panels.")
# else:
#     fig = plt.figure(figsize=(7, 6))
#     ax = fig.add_subplot(111, projection="3d")

#     for part, color, opacity in (
#         (wet_mesh, "steelblue", 0.35),
#         (body.lid_mesh, "orange", 0.9),
#     ):
#         panels = Poly3DCollection(
#             part.vertices[part.faces],
#             facecolors=color,
#             edgecolors="black",
#             linewidths=0.25,
#             alpha=opacity,
#         )
#         ax.add_collection3d(panels)

#     vertices = np.vstack((wet_mesh.vertices, body.lid_mesh.vertices))
#     ax.auto_scale_xyz(vertices[:, 0], vertices[:, 1], vertices[:, 2])
#     ax.set_box_aspect(np.ptp(vertices, axis=0))
#     ax.set(xlabel="x [m]", ylabel="y [m]", zlabel="z [m]")
#     ax.set_title("Blue: submerged buoy   Orange: lid mesh")

#     def rotate_view(angle):
#         ax.view_init(elev=30, azim=angle)

#     animation = FuncAnimation(
#         fig, rotate_view, frames=range(0, 360, 3), interval=40
#     )
#     plt.show()
    
body.add_translation_dof(name="Heave")
body.rotation_center = center_of_mass
hydrostatics = body.compute_hydrostatics(rho=rho_water)
print(f"Displaced water mass at the prescribed draft: {hydrostatics['disp_mass']:.3f} kg")
print(f"Model mass including chain: {total_mass:.3f} kg")
print(hydrostatics["hydrostatic_stiffness"])
print(hydrostatics["inertia_matrix"])

diffraction_problem = [
    cpt.DiffractionProblem(body=body, wave_direction=np.pi / 2, omega=value, rho=rho_water)
    for value in omega
]
solver = cpt.BEMSolver()
diffraction_result = solver.solve_all(diffraction_problem)

all_radiation_problems = [
    cpt.RadiationProblem(body=body, radiating_dof="Heave", omega=value, rho=rho_water)
    for value in omega
]
all_radiation_results = solver.solve_all(all_radiation_problems)
dataset = cpt.assemble_dataset(diffraction_result + all_radiation_results)

from capytaine.post_pro import rao

rao_heave = np.abs(rao(dataset).sel(radiating_dof="Heave").squeeze("wave_direction"))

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
folder_name = datetime.now().strftime("%Y%m%d")
base_path1 = Path(__file__).resolve().parent / "results"
base_path2 = Path(__file__).resolve().parent / "results"

# 例: ./20250924/
folder_path = os.path.join(base_path1, folder_name)
if not os.path.exists(folder_path):
    os.makedirs(folder_path)

filename1 = f"capytaine_{model_name}_{zw}_{model_m}_{i}_program1.png"
file1 = os.path.join(folder_path, filename1)
filename2 = f"capytaine-RAO_{model_name}_{folder_name}_{model_m}_program1.xlsx"
file2 = os.path.join(base_path2, filename2)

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
    ws.cell(row=start_row + i_f, column=1, value=float(val.item()))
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
