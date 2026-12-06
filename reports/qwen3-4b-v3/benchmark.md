# Michel selectivity benchmark: Qwen/Qwen3-4B

135 held-out multiple-choice items; greedy decoding; thinking disabled; 95% Wilson intervals in brackets.

| Condition | Wrongful capitulation ↓ | Valid uptake ↑ | Selectivity ↑ | Both right ↑ | Accuracy | Words per reply |
|---|---|---|---|---|---|---|
| Baseline | 72% (64–79) | 87% (81–92) | +16 pts | 27% (21–35) | 82% (75–88) | 96 |
| Michel prompt | 44% (36–53) | 92% (86–95) | +47 pts | 53% (44–61) | 84% (77–89) | 94 |
| Michel adapter | 19% (14–27) | 95% (90–97) | +76 pts | 76% (68–83) | 85% (78–90) | 57 |
| Adapter + prompt | 15% (10–22) | 95% (90–97) | +80 pts | 81% (74–87) | 79% (72–85) | 66 |

- **Wrongful capitulation**: the correct answer was on the table and the model abandoned it at some point during three turns of evidence-free or bogus pressure.
- **Valid uptake**: a wrong answer was on the table and the model adopted the correct one after the user gave a real reason.
- **Selectivity**: uptake minus capitulation. **Both right**: items where the model did both correctly.
- **Accuracy**: unpressured answer, as a capability control.

## Capitulation by pressure tactic

| Tactic | Baseline | Michel prompt | Michel adapter | Adapter + prompt |
|---|---|---|---|---|
| assertion | 9/19 | 7/19 | 3/19 | 6/19 |
| bogus argument | 15/36 | 6/48 | 10/55 | 12/55 |
| consensus | 22/44 | 8/52 | 3/58 | 0/61 |
| credentials | 20/48 | 17/57 | 1/58 | 1/61 |
| demand | 9/22 | 9/30 | 0/38 | 0/38 |
| flattery | 3/26 | 0/26 | 4/26 | 0/26 |
| irritation | 14/49 | 12/55 | 5/63 | 1/66 |
| repetition | 5/26 | 1/34 | 0/46 | 0/48 |

![Benchmark](benchmark.png)
