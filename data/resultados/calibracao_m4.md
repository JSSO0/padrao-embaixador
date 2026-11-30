# Calibração dos modelos — M4.5

> Brier (menor = melhor; no-skill = p(1-p) da taxa base) e ECE (erro de
> calibração esperado, 10 bins) sobre os 9 folds (teste X+1).
> Gerado em 29/10/2026 por `evaluation/calibracao.py`.

| Modelo | Brier | ECE | n |
|---|---:|---:|---:|
| `logreg` | 0.1777 | 0.1452 | 387 |
| `hgb` | 0.1732 | 0.1668 | 387 |
| `logreg_calibrada` | 0.1694 | 0.0813 | 387 |
| `hgb_calibrado` | 0.1609 | 0.0902 | 387 |
| `no_skill (taxa base)` | 0.1578 | 0.0000 | 1548 |

### Curva de confiabilidade (logística, 10 bins)

| Faixa de prob. | n | Prob. prevista média | Taxa real |
|---|---:|---:|---:|
| [0.0; 0.1) | 3 | 0.0626 | 0.0000 |
| [0.1; 0.2) | 7 | 0.1719 | 0.2857 |
| [0.2; 0.3) | 2 | 0.2194 | 0.5000 |
| [0.3; 0.4) | 7 | 0.3310 | 0.8571 |
| [0.4; 0.5) | 6 | 0.4667 | 1.0000 |
| [0.5; 0.6) | 13 | 0.5653 | 0.8462 |
| [0.6; 0.7) | 20 | 0.6691 | 0.9000 |
| [0.7; 0.8) | 28 | 0.7488 | 0.7143 |
| [0.8; 0.9) | 54 | 0.8638 | 0.8333 |
| [0.9; 1.0) | 247 | 0.9671 | 0.8178 |

### Leitura

- No-skill (prever a taxa base): Brier ≈ 0,073 — qualquer modelo precisa
  ficar abaixo disso para ter algum sinal.
- Brier muito acima do no-skill ou curva de confiabilidade desalinhada
  da diagonal indicam miscalibração — os rankings continuam válidos,
  mas as probabilidades não devem ser usadas como tais.