
import time
import numpy as np


class GPULinearSolver:

    # ==========================================
    # GPUソルバーの初期設定
    # ==========================================

    def __init__(self, precision="double"):

        import torch

        self.torch = torch

        # CUDAの利用可否を確認
        if not torch.cuda.is_available():
            raise RuntimeError(
                "CUDA対応GPUが見つかりません"
            )

        self.device = torch.device("cuda")

        # 計算精度の設定
        if precision == "double":
            self.dtype = torch.complex128

        elif precision == "single":
            self.dtype = torch.complex64

        else:
            raise ValueError(
                "precisionの設定が不正です"
            )

        # LU分解のキャッシュ
        self.cached_matrix = None
        self.cached_lu = None

        # 計算情報の記録
        self.factor_count = 0
        self.cache_hits = 0
        self.total_time = 0.0

        print("\n=== GPUソルバー初期化 ===")
        print("GPU:", torch.cuda.get_device_name(0))
        print("計算精度:", self.dtype)


    # ==========================================
    # GPUによる連立方程式の計算
    # ==========================================

    def __call__(self, A, b):

        torch = self.torch

        start = time.perf_counter()

        # ======================================
        # LU分解
        # ======================================

        # 新しい行列の場合のみLU分解を実行
        if A is not self.cached_matrix:

            # 古いキャッシュを解放
            self.cached_matrix = None
            self.cached_lu = None

            # CPUからGPUへ行列を転送
            A_gpu = torch.as_tensor(
                np.asarray(A),
                dtype=self.dtype,
                device=self.device
            )

            # GPU上でLU分解
            self.cached_lu = torch.linalg.lu_factor(
                A_gpu
            )

            # 行列を記憶
            self.cached_matrix = A

            # 不要になった行列を解放
            del A_gpu

            self.factor_count += 1

            print(
                f"[GPU] LU分解 #{self.factor_count}"
                f" | 行列サイズ: {A.shape}"
            )

        # 同じ行列の場合はLU分解を再利用
        else:

            self.cache_hits += 1

            print("[GPU] LU分解を再利用")


        # ======================================
        # 右辺ベクトルをGPUへ転送
        # ======================================

        b_gpu = torch.as_tensor(
            np.asarray(b),
            dtype=self.dtype,
            device=self.device
        ).reshape(-1, 1)


        # ======================================
        # 連立方程式を解く
        # ======================================

        x_gpu = torch.linalg.lu_solve(
            *self.cached_lu,
            b_gpu
        )


        # ======================================
        # 計算結果をCPUへ戻す
        # ======================================

        result = x_gpu.reshape(-1).cpu().numpy()

        torch.cuda.synchronize()


        # ======================================
        # 計算時間の記録
        # ======================================

        elapsed = time.perf_counter() - start

        self.total_time += elapsed

        print(
            f"[GPU] 処理時間: {elapsed:.3f} 秒"
        )

        return result


    # ==========================================
    # GPU計算結果の表示
    # ==========================================

    def summary(self):

        print("\n=== GPU計算結果 ===")

        print(
            "LU分解回数:",
            self.factor_count
        )

        print(
            "再利用回数:",
            self.cache_hits
        )

        print(
            f"GPUソルバー処理時間: "
            f"{self.total_time:.2f} 秒"
        )
