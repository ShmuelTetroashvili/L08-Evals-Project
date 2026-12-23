# Confusion Matrix Evaluation (Human vs. Automated Judges)

Positive class = meaning kept (`yes`).

## Summary Metrics

| Judge | TP | FP | FN | TN | Accuracy | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LLM judge (`meaning_preserved`) | 10 | 7 | 0 | 23 | 0.825 | 0.588 | 1.000 |
| `cosine_sim >= 0.85` | 10 | 10 | 0 | 20 | 0.750 | 0.500 | 1.000 |

**Conclusion:** LLM judge (`meaning_preserved`) agrees more with humans.

### 1. LLM Judge (`meaning_preserved`)

| | Pred: Yes | Pred: No |
| --- | ---: | ---: |
| **Human: Yes** | TP = 10 | FN = 0 |
| **Human: No** | FP = 7 | TN = 23 |

- Accuracy: **0.825** | Precision: **0.588** | Recall: **1.000**

### 2. Cosine Threshold (`cosine_sim >= 0.85`)

| | Pred: Yes | Pred: No |
| --- | ---: | ---: |
| **Human: Yes** | TP = 10 | FN = 0 |
| **Human: No** | FP = 10 | TN = 20 |

- Accuracy: **0.750** | Precision: **0.500** | Recall: **1.000**

## Per-Row Comparison

| id | human_kept | meaning_preserved | cosine_sim | cosine>=0.85 |
| --- | --- | --- | ---: | --- |
| `t5_word_0.1_s43` | no | no | 0.736 | no |
| `t1_char_0.2_s44` | yes | yes | 0.990 | yes |
| `t4_char_0.1_s43` | yes | yes | 0.992 | yes |
| `t3_word_0.5_s43` | no | no | 0.346 | no |
| `t6_char_0.5_s44` | no | no | 0.133 | no |
| `t5_char_0.3_s42` | no | yes | 0.919 | yes |
| `t4_word_0.2` | no | no | 0.628 | no |
| `t3_word_0.1_s42` | no | no | 0.760 | no |
| `t2_none_0` | yes | yes | 0.971 | yes |
| `t6_word_0.3_s43` | no | no | 0.818 | no |
| `t3_word_0.3_s43` | no | no | 0.499 | no |
| `t1_char_0.5_s43` | no | no | 0.964 | yes |
| `t5_word_0.4_s42` | no | no | 0.415 | no |
| `t2_char_0.5_s42` | no | no | 0.881 | yes |
| `t1_char_0.1_s43` | yes | yes | 0.989 | yes |
| `t3_none_0_s43` | yes | yes | 0.974 | yes |
| `t5_word_0.5_s44` | no | no | 0.575 | no |
| `t5_none_0_s44` | yes | yes | 0.953 | yes |
| `t4_word_0.4_s43` | no | no | 0.481 | no |
| `t2_char_0.3_s42` | no | yes | 0.934 | yes |
| `t6_char_0.2_s42` | no | yes | 0.962 | yes |
| `t6_word_0.1_s42` | no | no | 0.826 | no |
| `t4_char_0.2_s44` | yes | yes | 0.990 | yes |
| `t4_word_0.3_s44` | no | no | 0.547 | no |
| `t4_char_0.4_s44` | no | yes | 0.956 | yes |
| `t2_char_0.4_s44` | no | yes | 0.959 | yes |
| `t5_char_0.4_s42` | no | no | 0.877 | yes |
| `t1_char_0.3_s44` | yes | yes | 0.989 | yes |
| `t2_char_0.1_s44` | yes | yes | 0.864 | yes |
| `t3_char_0.3_s43` | no | yes | 0.814 | no |
| `t2_word_0.5_s42` | no | no | 0.402 | no |
| `t3_word_0.2_s44` | no | no | 0.604 | no |
| `t6_char_0.1_s44` | no | yes | 0.978 | yes |
| `t6_word_0.4_s43` | no | no | 0.475 | no |
| `t1_word_0.5_s43` | no | no | 0.415 | no |
| `t2_word_0.2_s43` | no | no | 0.494 | no |
| `t1_none_0` | yes | yes | 0.990 | yes |
| `t3_char_0.5_s44` | no | no | 0.926 | yes |
| `t5_word_0.2_s43` | no | no | 0.664 | no |
| `t1_word_0.4` | no | no | 0.637 | no |
