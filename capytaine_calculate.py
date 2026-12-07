
import capytaine as cpt
import numpy as np
import time
import sys
import os
import getpass
import socket
from pathlib import Path
from datetime import datetime
import matplotlib.pyplot as plt
from openpyxl import Workbook

cpt.set_logging('INFO')

# ==========================================
# モデルの読み込み
# ==========================================

mesh_path = sys.argv[1]
model_name = Path(mesh_path).stem
mesh = cpt.load_mesh(mesh_path)

# 軸の向きを修正
mesh.rotate_x(np.pi / 2)

# 重複する頂点・面の処理
mesh.merge_duplicates()
face_keys = np.sort(mesh.faces, axis=1)
_, keep_indices = np.unique(
    face_keys, axis=0, return_index=True
)

mesh = cpt.Mesh(
    vertices=mesh.vertices,
    faces=mesh.faces[np.sort(keep_indices)]
)

start_time = time.time()

# ==========================================
# 解析条件の読み込み
# ==========================================

zw = float(sys.argv[2])
datan = int(sys.argv[3])
fe = float(sys.argv[4])
fs = float(sys.argv[5])

f = np.linspace(fs, fe, datan)
i = int(sys.argv[6])

model_g = float(sys.argv[7])
model_m = float(sys.argv[8])
ballast_m = float(sys.argv[9])
ballast_g = float(sys.argv[10])

rho_water = 1000
omega = 2 * np.pi * f

# ==========================================
# 単位変換・重心計算
# ==========================================

zwm = zw * 1e-3
model_gm = model_g * 1e-3
model_mm = model_m * 1e-3
ballast_mm = ballast_m * 1e-3
ballast_gm = ballast_g * 1e-3

total_mass = model_mm + ballast_mm

combined_cog = (
    model_mm * model_gm
    + ballast_mm * ballast_gm
) / total_mass

print(
    f"Combined centre of mass above the buoy bottom: "
    f"{combined_cog * 1000:.2f} mm"
)

# ==========================================
# メッシュ処理
# ==========================================

# ブイの底を z = -喫水 に移動
mesh.translate(
    (0.0, 0.0, -zwm - mesh.vertices[:, 2].min())
)

center_of_mass = (
    0.0,
    0.0,
    combined_cog - zwm
)

# 没水部分の取り出し
wet_mesh = mesh.immersed_part()

# Lid meshの生成
lid_mesh = wet_mesh.generate_lid(z=0.0)

body = cpt.FloatingBody(
    mesh=wet_mesh,
    lid_mesh=lid_mesh,
    center_of_mass=center_of_mass,
    mass=total_mass,
)

# ==========================================
# メッシュ確認用アニメーション
# ==========================================

# 使用する場合はコメントアウトを解除

# from matplotlib.animation import FuncAnimation
# from mpl_toolkits.mplot3d.art3d import Poly3DCollection

# if body.lid_mesh is None or body.lid_mesh.nb_faces == 0:
#     print("Lid mesh has no panels.")
# else:
#     fig = plt.figure(figsize=(7, 6))
#     ax = fig.add_subplot(111, projection="3d")
#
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
#
#     vertices = np.vstack(
#         (wet_mesh.vertices, body.lid_mesh.vertices)
#     )
#
#     ax.auto_scale_xyz(
#         vertices[:, 0],
#         vertices[:, 1],
#         vertices[:, 2]
#     )
#
#     ax.set_box_aspect(np.ptp(vertices, axis=0))
#     ax.set(xlabel="x [m]", ylabel="y [m]", zlabel="z [m]")
#     ax.set_title("Blue: submerged buoy   Orange: lid mesh")
#
#     def rotate_view(angle):
#         ax.view_init(elev=30, azim=angle)
#
#     animation = FuncAnimation(
#         fig, rotate_view,
#         frames=range(0, 360, 3),
#         interval=40
#     )
#
#     plt.show()

# ==========================================
# 静水力計算
# ==========================================

body.add_translation_dof(name="Heave")
body.rotation_center = center_of_mass

hydrostatics = body.compute_hydrostatics(
    rho=rho_water
)

print(
    f"Displaced water mass at the prescribed draft: "
    f"{hydrostatics['disp_mass']:.3f} kg"
)

print(f"Model mass including chain: {total_mass:.3f} kg")
print(hydrostatics["hydrostatic_stiffness"])
print(hydrostatics["inertia_matrix"])

# ==========================================
# 回折解析
# ==========================================

diffraction_problem = [
    cpt.DiffractionProblem(
        body=body,
        wave_direction=np.pi / 2,
        omega=value,
        rho=rho_water
    )
    for value in omega
]

solver = cpt.BEMSolver()

diffraction_result = solver.solve_all(
    diffraction_problem
)

# ==========================================
# 放射解析
# ==========================================

all_radiation_problems = [
    cpt.RadiationProblem(
        body=body,
        radiating_dof="Heave",
        omega=value,
        rho=rho_water
    )
    for value in omega
]

all_radiation_results = solver.solve_all(
    all_radiation_problems
)

dataset = cpt.assemble_dataset(
    diffraction_result + all_radiation_results
)

# ==========================================
# RAO計算
# ==========================================

from capytaine.post_pro import rao

rao_heave = np.abs(
    rao(dataset)
    .sel(radiating_dof="Heave")
    .squeeze("wave_direction")
)

print("\n=== Heave方向のRAO値 ===\nRAO[-]\n")

for fi, rao_val in zip(f, rao_heave.values):
    print(f"{float(rao_val.item()):.6f}")

# ==========================================
# 計算時間
# ==========================================

end_time = time.time()
elapsed_time = end_time - start_time

hours, rem = divmod(elapsed_time, 3600)
minutes, seconds = divmod(rem, 60)

# ==========================================
# PCの自動判別
# ==========================================

username = getpass.getuser().lower()

PC_NAMES = {
    "yuki": "desktop",
    "kogur": "laptop"
}

pc_type = PC_NAMES.get(
    username,
    socket.gethostname().lower()
)

# ==========================================
# 保存フォルダの設定
# ==========================================

now = datetime.now()

folder_name = now.strftime("%Y%m%d")

BASE_DIR = Path(__file__).resolve().parent

RESULTS_DIR = BASE_DIR / "results" / folder_name

RESULTS_DIR.mkdir(
    parents=True,
    exist_ok=True
)

# ==========================================
# PNG・Excel共通のファイル名
# ==========================================

base_filename = f"{model_name}_{zw}_{pc_type}"

filename = base_filename

# 同名ファイルの上書き防止
count = 2

while (
    (RESULTS_DIR / f"{filename}.png").exists()
    or
    (RESULTS_DIR / f"{filename}.xlsx").exists()
):
    filename = f"{base_filename}_{count:02d}"
    count += 1

file1 = RESULTS_DIR / f"{filename}.png"
file2 = RESULTS_DIR / f"{filename}.xlsx"

# ==========================================
# PNGグラフ保存
# ==========================================

plt.figure()

plt.plot(
    f,
    rao_heave,
    label="|RAO| in Heave"
)

plt.xlabel("Frequency [Hz]")
plt.ylabel("RAO [-]")
plt.title("Heave RAO (from capytaine.post_pro.rao)")
plt.grid(True)
plt.legend()

plt.savefig(file1)
plt.close()

# ==========================================
# Excel保存
# ==========================================

wb = Workbook()
ws = wb.active
ws.title = "RAO"

ws.cell(row=1, column=1, value="Frequency [Hz]")
ws.cell(row=1, column=2, value="RAO [-]")

for i_f, val in enumerate(f, start=2):
    ws.cell(
        row=i_f,
        column=1,
        value=float(val.item())
    )

for i_r, val in enumerate(rao_heave, start=2):
    ws.cell(
        row=i_r,
        column=2,
        value=float(val.item())
    )

ws.column_dimensions["A"].width = 20
ws.column_dimensions["B"].width = 20

# ==========================================
# 解析条件の記録
# ==========================================

ws_conditions = wb.create_sheet("Conditions")

conditions = [
    ("解析日時", now.strftime("%Y/%m/%d %H:%M:%S")),
    ("使用PC", pc_type),
    ("PC名", socket.gethostname()),
    ("モデル名", model_name),
    ("モデルファイル", Path(mesh_path).name),
    ("喫水 [mm]", zw),
    ("ブイ質量 [g]", model_m),
    ("ブイ重心 [mm]", model_g),
    ("バラスト質量 [g]", ballast_m),
    ("バラスト重心 [mm]", ballast_g),
    ("合計質量 [g]", total_mass * 1000),
    ("合成重心 [mm]", combined_cog * 1000),
    ("排水質量 [kg]", float(hydrostatics["disp_mass"])),
    ("最低周波数 [Hz]", fs),
    ("最高周波数 [Hz]", fe),
    ("周波数分割数", datan),
    ("水の密度 [kg/m3]", rho_water),
    ("ループ番号", i),
    ("Python", sys.version.split()[0]),
    ("Capytaine", cpt.__version__),
    ("計算時間 [s]", elapsed_time),
]

ws_conditions.append(["解析条件", "設定値"])

for condition in conditions:
    ws_conditions.append(condition)

ws_conditions.column_dimensions["A"].width = 30
ws_conditions.column_dimensions["B"].width = 35

wb.save(file2)

# ==========================================
# 結果表示
# ==========================================

print("\n========== 保存完了 ==========")
print(f"使用PC: {pc_type}")
print(f"保存先: {RESULTS_DIR}")
print(f"PNG   : {file1.name}")
print(f"Excel : {file2.name}")

print(
    f"\n計算時間: "
    f"{int(hours)}時間 "
    f"{int(minutes)}分 "
    f"{int(seconds)}秒\n"
)
