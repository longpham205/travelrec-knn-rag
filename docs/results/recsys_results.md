| kịch bản | mô hình | Recall@10 | Recall@10 CI95 | NDCG@10 | MRR | p vs MostPop |
|---|---|---|---|---|---|---|
| toàn cục | Random | 0.0188 | [0.0100, 0.0288] | 0.0087 | 0.013 | 0.0 |
| toàn cục | MostPop | 0.1103 | [0.0890, 0.1328] | 0.056 | 0.0525 | 1.0 |
| toàn cục | UserKNN(k=50,cosine,shrink=0) | 0.1303 | [0.1078, 0.1541] | 0.0645 | 0.0614 | 0.0845 |
| toàn cục | ItemKNN(k=200,cosine,shrink=20) | 0.1065 | [0.0864, 0.1278] | 0.055 | 0.0554 | 0.7449 |
| theo thành phố | Random | 0.1516 | [0.1266, 0.1767] | 0.0716 | 0.0752 | 0.0 |
| theo thành phố | MostPop | 0.3784 | [0.3446, 0.4123] | 0.2069 | 0.1805 | 1.0 |
| theo thành phố | UserKNN(k=50,cosine,shrink=0) | 0.5201 | [0.4849, 0.5539] | 0.2718 | 0.2213 | 0.0 |
| theo thành phố | ItemKNN(k=200,cosine,shrink=20) | 0.4787 | [0.4436, 0.5125] | 0.2467 | 0.2003 | 0.0 |
