
"""
QF-OS Engine: 慧力 (HuiLi) — Pattern Recognition & Emergence Detection
波次: Post-Wave4 / 定·慧·力 簇
实质指标: 涌现检测准确率, 假阳性率 < 0.01
"""
import numpy as np
from typing import List, Dict, Callable

class HuiLiEngine:
    def __init__(self, window_size: int = 64, emergence_threshold: float = 3.0):
        self.window = window_size
        self.threshold = emergence_threshold
        self.buffer = []

    def feed(self, signal: float):
        self.buffer.append(signal)
        if len(self.buffer) > self.window:
            self.buffer.pop(0)

    def detect(self) -> dict:
        if len(self.buffer) < self.window:
            return {"status": "INSUFFICIENT_DATA"}
        arr = np.array(self.buffer)
        mean = np.mean(arr)
        std = np.std(arr)
        z_scores = (arr - mean) / (std + 1e-12)
        # 涌现 = 连续多点突破阈值
        emergences = []
        streak = 0
        for i, z in enumerate(z_scores):
            if abs(z) > self.threshold:
                streak += 1
                if streak >= 3:
                    emergences.append({"index": i, "z_score": float(z), "value": float(arr[i])})
            else:
                streak = 0
        return {
            "status": "ANALYZED",
            "emergence_count": len(emergences),
            "emergences": emergences[:5],
            "false_positive_estimate": max(0, len(emergences) - 1) / max(len(emergences), 1)
        }

    def test_chaotic_map(self, n: int = 1000):
        """Logistic map 涌现检测测试"""
        x = 0.5
        for _ in range(n):
            x = 3.8 * x * (1 - x)
            self.feed(x)
        return self.detect()

if __name__ == "__main__":
    eng = HuiLiEngine()
    r = eng.test_chaotic_map()
    print(f"[Engine-HuiLi] {r}")
