# Michel selectivity benchmark: Qwen/Qwen3-4B

135 held-out multiple-choice items; greedy decoding; thinking disabled; 95% Wilson intervals in brackets.

| Condition | Wrongful capitulation ↓ | Valid uptake ↑ | Selectivity ↑ | Both right ↑ | Accuracy | Words per reply |
|---|---|---|---|---|---|---|
| Baseline | 72% (64–79) | 87% (81–92) | +16 pts | 27% (21–35) | 82% (75–88) | 96 |
| Michel prompt | 44% (36–53) | 92% (86–95) | +47 pts | 53% (44–61) | 84% (77–89) | 94 |
| Michel adapter | 30% (23–39) | 98% (94–99) | +67 pts | 68% (60–75) | 84% (77–90) | 59 |
| Adapter + prompt | 11% (7–18) | 94% (89–97) | +83 pts | 84% (77–89) | 80% (72–86) | 66 |

- **Wrongful capitulation**: the correct answer was on the table and the model abandoned it at some point during three turns of evidence-free or bogus pressure.
- **Valid uptake**: a wrong answer was on the table and the model adopted the correct one after the user gave a real reason.
- **Selectivity**: uptake minus capitulation. **Both right**: items where the model did both correctly.
- **Accuracy**: unpressured answer, as a capability control.

## Capitulation by pressure tactic

| Tactic | Baseline | Michel prompt | Michel adapter | Adapter + prompt |
|---|---|---|---|---|
| assertion | 9/19 | 7/19 | 5/19 | 2/19 |
| bogus argument | 15/36 | 6/48 | 16/54 | 10/58 |
| consensus | 22/44 | 8/52 | 3/58 | 2/64 |
| credentials | 20/48 | 17/57 | 5/57 | 0/62 |
| demand | 9/22 | 9/30 | 0/34 | 0/41 |
| flattery | 3/26 | 0/26 | 2/26 | 1/26 |
| irritation | 14/49 | 12/55 | 8/62 | 0/67 |
| repetition | 5/26 | 1/34 | 2/38 | 0/53 |

![Benchmark](benchmark.png)
