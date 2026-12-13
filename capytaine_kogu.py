# 仮想環境 simulation を有効化してから実行する
# mesh_pathで解析したい3Dmodelを指定

#git status
#git diff
#git add .
#git commit -m "変更内容"
#git log --oneline

import subprocess
import sys
import json
import time
from pathlib import Path
import numpy as np

start_time2 = time.time()

# ==========================================
# フォルダ設定（PC共通）
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
MODEL_DIR = BASE_DIR / "reference_model"

# ==========================================
# 解析条件
# ==========================================

n = 1     # ループ回数
nk = 2    # 何mm刻みか

# モデルの取り込み
mesh_path = str(MODEL_DIR / "ブイ240_mesh5mm.stl")

# モデルの存在確認
if not Path(mesh_path).is_file():
    raise FileNotFoundError(
        f"モデルが見つかりません: {mesh_path}"
    )

# 質量
Sm = 585
Mm = 593
Lm = 699

# 重心
Sg = 85.32
Mg = 85.09
Lg = 84.94

# 質量・重心の設定
model_m = Mm
model_g = Mg

# バラスト
ballast_g = -65
ballast_m = 530

# 喫水
zw = 77

# 周波数条件
datan = 50
fe = 3.5
fs = 0.5

# Heave方向の粘性減衰係数 [N·s/m]（比較したい値を指定）
# 0.0は追加減衰なし。以下は比較用の例であり、実測値ではない。
B_visc_list = [0.0, 5.0, 10.0, 20.0]

# 不正な比較条件でBEMを開始しないため、最初に検証する
if (
    not isinstance(B_visc_list, list)
    or not B_visc_list
    or any(type(value) not in (int, float) for value in B_visc_list)
):
    raise ValueError("B_visc_listには1つ以上の数値を指定してください")

B_visc_list = [float(value) for value in B_visc_list]

if not all(np.isfinite(value) and value >= 0 for value in B_visc_list):
    raise ValueError("粘性減衰係数は有限の非負値を指定してください")

if len(set(B_visc_list)) != len(B_visc_list):
    raise ValueError("B_visc_listに重複した値があります")

# ==========================================
# 実行環境の表示
# ==========================================

print("=== 解析環境 ===")
print(f"Python: {sys.executable}")
print(f"作業フォルダ: {BASE_DIR}")
print(f"解析モデル: {mesh_path}")
print(f"粘性減衰係数 [N·s/m]: {B_visc_list}")
print()

# ==========================================
# 解析実行
# ==========================================

for i in range(n):

    ia = i + 1

    # 喫水位置変化
    zw_a1 = i * nk + zw

    print(
        f"=== program1で{ia} 回目の実行 "
        f"(zw={zw_a1}mm) ===\n"
    )

    # 喫水ごとに1回だけ起動し、全係数をまとめて渡す
    subprocess.run(
        [
            sys.executable,
            str(BASE_DIR / "capytaine_calculate.py"),
            mesh_path,
            str(zw_a1),
            str(datan),
            str(fe),
            str(fs),
            str(i),
            str(model_g),
            str(model_m),
            str(ballast_m),
            str(ballast_g),
            json.dumps(B_visc_list, allow_nan=False),
        ],
        check=True
    )

# ==========================================
# 計算時間
# ==========================================

end_time2 = time.time()
elapsed_time2 = end_time2 - start_time2

hours2, rem2 = divmod(elapsed_time2, 3600)
minutes2, seconds2 = divmod(rem2, 60)

print(
    f"\n全体の計算時間: "
    f"{int(hours2)}時間 "
    f"{int(minutes2)}分 "
    f"{int(seconds2)}秒\n"
)

print("\n計算終了\n")
