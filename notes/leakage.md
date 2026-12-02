# 时间序列预测的数据泄露

## 日前预测的可用信息

数据泄露会让模型在训练或评估时使用实际发布预测时还无法取得的信息。进行日前预测时，目标日实测气象数据和目标日实测功率在发布时尚未产生。可以使用发布时间早于预测截点的气象预报，以及当时已经收到的历史功率。[scikit-learn 数据泄露指南](https://scikit-learn.org/stable/common_pitfalls.html#data-leakage)

## 按时间切分训练、验证与测试数据

时间序列预测应按时间划分训练、验证和测试数据，用较早的数据拟合模型，在较晚的数据上评估。标准化使用的均值和标准差应从训练集计算，再应用到验证集和测试集。构造多步预测样本时，还要检查训练样本的预测目标会不会跨入验证或测试时段。[scikit-learn 时间序列切分文档](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)
