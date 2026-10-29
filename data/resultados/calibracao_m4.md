# Calibração dos modelos — M4.5

> Brier (menor = melhor; no-skill = p(1-p) da taxa base) e ECE (erro de
> calibração esperado, 10 bins) sobre os 9 folds (teste X+1).
> Gerado em 29/10/2026 por `evaluation/calibracao.py`.

| Modelo | Brier | ECE | n |
|---|---:|---:|---:|
| `logreg` | 0.1951 | 0.1364 | 387 |
| `hgb` | 0.2058 | 0.1891 | 387 |
| `logreg_calibrada` | 0.1822 | 0.0792 | 387 |
| `hgb_calibrado` | 0.1786 | 0.0775 | 387 |
| `no_skill (taxa base)` | 0.1757 | 0.0000 | 1548 |

### Curva de confiabilidade (logística, 10 bins)

| Faixa de prob. | n | Prob. prevista média | Taxa real |
|---|---:|---:|---:|
| [0.0; 0.1) | 4 | 0.0671 | 0.2500 |
| [0.1; 0.2) | 9 | 0.1767 | 0.3333 |
| [0.2; 0.3) | 5 | 0.2567 | 0.8000 |
| [0.3; 0.4) | 5 | 0.3737 | 0.8000 |
| [0.4; 0.5) | 9 | 0.4401 | 0.6667 |
| [0.5; 0.6) | 20 | 0.5503 | 0.8000 |
| [0.6; 0.7) | 27 | 0.6464 | 0.7778 |
| [0.7; 0.8) | 45 | 0.7512 | 0.7111 |
| [0.8; 0.9) | 66 | 0.8545 | 0.8333 |
| [0.9; 1.0) | 197 | 0.9595 | 0.7970 |

### Leitura

- No-skill (prever a taxa base): Brier ≈ 0,073 — qualquer modelo precisa
  ficar abaixo disso para ter algum sinal.
- Brier muito acima do no-skill ou curva de confiabilidade desalinhada
  da diagonal indicam miscalibração — os rankings continuam válidos,
  mas as probabilidades não devem ser usadas como tais.