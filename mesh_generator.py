
import gmsh
import capytaine as cpt
import numpy as np
from pathlib import Path


# ==========================================
# メッシュ生成条件
# ==========================================

model = "ブイ280.step"

mesh_size = 5.0  # mm

show_mesh = True


# ==========================================
# ファイルパス設定
# ==========================================

BASE_DIR = Path(__file__).resolve().parent

MODEL_DIR = BASE_DIR / "reference_model"

step_path = MODEL_DIR / model

output_path = MODEL_DIR / (
    f"{step_path.stem}_mesh{mesh_size:g}mm.stl"
)

if not step_path.exists():
    raise FileNotFoundError(step_path)


# ==========================================
# Gmsh初期化
# ==========================================

gmsh.initialize()

try:

    gmsh.model.add(step_path.stem)

    # STEPの読み込み単位をmに指定
    gmsh.option.setString(
        "Geometry.OCCTargetUnit", "M"
    )

    # STEPファイル読み込み
    gmsh.model.occ.importShapes(str(step_path))

    gmsh.model.occ.synchronize()


    # ======================================
    # モデル寸法の確認
    # ======================================

    xmin, ymin, zmin, xmax, ymax, zmax = (
        gmsh.model.getBoundingBox(-1, -1)
    )

    print("\n=== モデル寸法 ===")

    print(f"X方向: {(xmax-xmin)*1000:.3f} mm")
    print(f"Y方向: {(ymax-ymin)*1000:.3f} mm")
    print(f"Z方向: {(zmax-zmin)*1000:.3f} mm")

    volumes = gmsh.model.getEntities(3)

    print(f"ソリッド数: {len(volumes)}")


    # ======================================
    # メッシュサイズ設定
    # ======================================

    mesh_size_m = mesh_size / 1000

    gmsh.option.setNumber(
        "Mesh.MeshSizeMin", mesh_size_m
    )

    gmsh.option.setNumber(
        "Mesh.MeshSizeMax", mesh_size_m
    )

    gmsh.option.setNumber(
        "Mesh.MeshSizeFromCurvature", 0
    )

    gmsh.option.setNumber(
        "Mesh.MeshSizeFromPoints", 0
    )

    gmsh.option.setNumber(
        "Mesh.MeshSizeExtendFromBoundary", 0
    )

    # 三角形メッシュ
    gmsh.option.setNumber("Mesh.Algorithm", 6)

    # 一次要素
    gmsh.option.setNumber("Mesh.ElementOrder", 1)


    # ======================================
    # 表面メッシュ生成
    # ======================================

    gmsh.model.mesh.generate(2)

    gmsh.model.mesh.removeDuplicateNodes()

    # バイナリSTLとして出力
    gmsh.option.setNumber("Mesh.Binary", 1)

    gmsh.write(str(output_path))

finally:

    gmsh.finalize()


# ==========================================
# Capytaineによるメッシュ品質確認
# ==========================================

mesh = cpt.load_mesh(str(output_path))

radii = mesh.faces_radiuses * 1000


print("\n========== メッシュ生成完了 ==========")

print(f"元モデル: {model}")
print(f"目標メッシュサイズ: {mesh_size} mm")

print(f"頂点数: {mesh.nb_vertices}")
print(f"メッシュ数: {mesh.nb_faces}")

print(f"最大半径: {np.max(radii):.3f} mm")
print(f"最小半径: {np.min(radii):.3f} mm")
print(f"平均半径: {np.mean(radii):.3f} mm")
print(f"中央値: {np.median(radii):.3f} mm")

print(
    "半径15.9mm超のパネル数:",
    np.sum(radii > 15.9)
)

print(f"\n保存先: {output_path}")


# ==========================================
# 3Dメッシュ表示
# ==========================================

if show_mesh:

    mesh.show()
