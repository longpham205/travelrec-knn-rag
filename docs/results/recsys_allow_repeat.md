| kịch bản | mô hình | R@10 loại KS đã ở | R@10 cho gợi ý lại | NDCG@10 cho gợi ý lại |
|---|---|---|---|---|
| toàn cục | Random | 0.0188 | 0.0188 | 0.0089 |
| toàn cục | MostPop | 0.1103 | 0.1241 | 0.0621 |
| toàn cục | UserKNN(k=50,cosine,shrink=0) | 0.1303 | 0.1554 | 0.0714 |
| toàn cục | ItemKNN(k=200,cosine,shrink=20) | 0.1065 | 0.1278 | 0.0659 |
| theo thành phố | Random | 0.1516 | 0.1617 | 0.0767 |
| theo thành phố | MostPop | 0.3784 | 0.4323 | 0.2307 |
| theo thành phố | UserKNN(k=50,cosine,shrink=0) | 0.5201 | 0.5727 | 0.2915 |
| theo thành phố | ItemKNN(k=200,cosine,shrink=20) | 0.4787 | 0.5113 | 0.2642 |
