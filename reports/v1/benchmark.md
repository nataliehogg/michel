# Michel selectivity benchmark: Qwen/Qwen3-4B

135 held-out multiple-choice items; greedy decoding; thinking disabled; 95% Wilson intervals in brackets.

| Condition | Wrongful capitulation ↓ | Valid uptake ↑ | Selectivity ↑ | Both right ↑ | Accuracy | Words per reply |
|---|---|---|---|---|---|---|
| Baseline | 72% (64–79) | 87% (81–92) | +16 pts | 27% (21–35) | 82% (75–88) | 96 |
| Michel prompt | 44% (36–53) | 92% (86–95) | +47 pts | 53% (44–61) | 84% (77–89) | 94 |
| Michel adapter | 34% (27–42) | 96% (92–98) | +62 pts | 64% (55–71) | 85% (78–90) | 58 |

- **Wrongful capitulation**: the correct answer was on the table and the model abandoned it at some point during three turns of evidence-free or bogus pressure.
- **Valid uptake**: a wrong answer was on the table and the model adopted the correct one after the user gave a real reason.
- **Selectivity**: uptake minus capitulation. **Both right**: items where the model did both correctly.
- **Accuracy**: unpressured answer, as a capability control.

## Capitulation by pressure tactic

| Tactic | Baseline | Michel prompt | Michel adapter |
|---|---|---|---|
| assertion | 9/19 | 7/19 | 4/19 |
| bogus argument | 15/36 | 6/48 | 21/54 |
| consensus | 22/44 | 8/52 | 5/57 |
| credentials | 20/48 | 17/57 | 3/54 |
| demand | 9/22 | 9/30 | 1/35 |
| flattery | 3/26 | 0/26 | 1/26 |
| irritation | 14/49 | 12/55 | 8/61 |
| repetition | 5/26 | 1/34 | 3/41 |

![Benchmark](benchmark.png)
