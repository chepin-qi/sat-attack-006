# PATHOS ND7/ND8 Fresh Run (SAT-ATTACK-007)

**Date**: 2026-12-04

## ND7 Nonlinear SEM Sweep

Latest run artifact: `/tmp/PATHOS_v2_ND7_NonlinearSEM.py.log`

```json
{
  "0.0": {
    "final_conflict": 0.37069020294000177,
    "avg_conflict": 0.4877919432395228,
    "peak_conflict": 0.9658161598427897
  },
  "0.2": {
    "final_conflict": 0.3574732762982685,
    "avg_conflict": 0.4755983711365991,
    "peak_conflict": 0.9783065303497148
  },
  "0.5": {
    "final_conflict": 0.4867485707737878,
    "avg_conflict": 0.45906617645085446,
    "peak_conflict": 0.8447651964546716
  },
  "0.8": {
    "final_conflict": 0.5405256256972112,
    "avg_conflict": 0.4415390032792178,
    "peak_conflict": 0.7630905303287543
  },
  "1.0": {
    "final_conflict": 0.3944832579084421,
    "avg_conflict": 0.4351055072937451,
    "peak_conflict": 0.7000418913473475
  }
}
```

## ND8 Multi-Agent REINFORCE Timing

Latest run artifact: `/tmp/PATHOS_v2_ND8_MARL_Timing.py.log`

```text
[PATHOS ND8] Training 5-agent intervention policy...
  [Ep 0] Return=-0.114, Final_conflict=0.000
  [Ep 100] Return=-0.118, Final_conflict=0.000
  [Ep 200] Return=-0.103, Final_conflict=0.000
  [Ep 300] Return=-0.052, Final_conflict=0.000
  [Ep 400] Return=-0.121, Final_conflict=0.000
[PATHOS ND8] Eval mean return: -0.088 ± 0.028
  A0 weights: [np.float64(-0.053), np.float64(-0.066), np.float64(-0.02), np.float64(0.016)]
  A1 weights: [np.float64(0.049), np.float64(-0.102), np.float64(0.126), np.float64(-0.096)]
  A2 weights: [np.float64(0.048), np.float64(-0.07), np.float64(-0.112), np.float64(0.086)]
  A3 weights: [np.float64(-0.071), np.float64(0.052), np.float64(-0.072), np.float64(0.055)]
  A4 weights: [np.float64(-0.101), np.float64(-0.042), np.float64(-0.118), np.float64(0.09)]
```

## Status

- ND7 sweep executes across saturation thresholds `(0.0, 0.2, 0.5, 0.8, 1.0)`.
- ND8 training/eval executes end-to-end.
- Latest eval mean return line:

> [PATHOS ND8] Eval mean return: -0.088 ± 0.028

No external dependency blocker remains for these self-tests.
