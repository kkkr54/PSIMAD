"""Пять заданий Spark MLlib на учебных данных из методички."""
import argparse
import json
from pathlib import Path
from pyspark.sql import SparkSession
from pyspark.sql import functions as F, Window
from pyspark.ml import Pipeline
from pyspark.ml.feature import StringIndexer, VectorAssembler, StandardScaler
from pyspark.ml.regression import LinearRegression
from pyspark.ml.classification import LogisticRegression, RandomForestClassifier, GBTClassifier
from pyspark.ml.evaluation import RegressionEvaluator, BinaryClassificationEvaluator
from pyspark.ml.tuning import ParamGridBuilder, CrossValidator

CARS=[(1,'Toyota',2015,12000,1.6),(2,'Ford',2018,45000,2.0),(3,'Toyota',2020,80000,2.5),(4,'Nissan',2012,8000,1.5),(5,'Ford',2019,50000,2.0),(6,'BMW',2021,150000,3.0),(7,'Nissan',2016,20000,1.6)]
REG=[(1,2010,150000,1.6,5000),(2,2015,80000,2.0,12000),(3,2018,40000,1.5,18000),(4,2020,15000,2.5,30000),(5,2012,120000,1.6,7500),(6,2022,5000,3.0,50000),(7,2016,60000,2.0,15000),(8,2019,30000,2.5,25000)]
CREDIT=[(1,50000,700,'Employed',1),(2,20000,600,'Unemployed',0),(3,80000,750,'Employed',1),(4,30000,620,'Employed',0),(5,120000,800,'Employed',1),(6,15000,550,'Unemployed',0),(7,45000,680,'Employed',1),(8,25000,590,'Unemployed',0),(9,60000,720,'Employed',1),(10,35000,640,'Employed',0)]
WINE=[(1,7.4,.70,0.,9.4,0),(2,7.8,.88,0.,9.8,0),(3,7.8,.76,.04,9.8,1),(4,11.2,.28,.56,9.8,1),(5,7.4,.70,0.,9.4,0),(6,7.4,.66,0.,9.4,0),(7,7.9,.60,.06,9.4,1),(8,7.3,.65,0.,10.,1),(9,7.8,.58,.02,9.5,1),(10,7.5,.50,.36,10.5,1),(11,6.7,.58,.08,9.2,0),(12,7.5,.50,.36,10.5,1)]
CHURN=[(1,45,'Month-to-month',75.5,1),(2,60,'One year',105.2,0),(3,22,'Month-to-month',55.,1),(4,30,'Two year',20.5,0),(5,55,'One year',90.,0),(6,40,'Month-to-month',85.5,1),(7,28,'Two year',25.,0),(8,65,'Month-to-month',100.5,1),(9,50,'One year',60.5,0),(10,35,'Two year',30.,0),(11,42,'Month-to-month',80.,1),(12,58,'One year',95.,0),(13,25,'Month-to-month',50.,1),(14,32,'Two year',22.5,0),(15,52,'One year',88.,0),(16,38,'Month-to-month',82.,1),(17,29,'Two year',26.,0),(18,62,'Month-to-month',98.,1),(19,48,'One year',65.,0),(20,36,'Two year',32.,0)]

def split(df):
 return df.orderBy(df.columns[0]).randomSplit([0.7,0.3],seed=42)

def auc(df,label):
 if df.select(label).distinct().count()<2:
  print('ROC AUC не определена: в тесте только один класс'); return None
 return BinaryClassificationEvaluator(labelCol=label,metricName='areaUnderROC').evaluate(df)

def show(df,*cols):
 df.select(*cols).show(50,truncate=False)

def task1(s):
 d=s.createDataFrame(CARS,['id','brand','year','price','engine_vol'])
 idx=StringIndexer(inputCol='brand',outputCol='brand_idx').fit(d)
 raw=VectorAssembler(inputCols=['brand_idx','year','engine_vol'],outputCol='raw_features').transform(idx.transform(d))
 m=StandardScaler(inputCol='raw_features',outputCol='scaled_features',withStd=True,withMean=True).fit(raw)
 out=m.transform(raw); print('Порядок категорий:',idx.labels); show(out,'id','price','scaled_features')
 return {'labels':idx.labels,'mean':list(m.mean),'std':list(m.std),'rows':[{'id':r.id,'price':r.price,'scaled_features':list(r.scaled_features)} for r in out.select('id','price','scaled_features').orderBy('id').collect()]}

def task2(s):
 d=s.createDataFrame(REG,['id','year','mileage','engine_vol','price']); train,test=split(d)
 a=VectorAssembler(inputCols=['year','mileage','engine_vol'],outputCol='features')
 m=LinearRegression(labelCol='price',featuresCol='features').fit(a.transform(train)); pred=m.transform(a.transform(test))
 print('Коэффициенты:',m.coefficients,' intercept:',m.intercept); show(pred,'id','price','prediction')
 r2=RegressionEvaluator(labelCol='price',metricName='r2').evaluate(pred) if pred.count()>1 else None
 print('R2:',r2); return {'train_ids':[r.id for r in train.select('id').collect()],'test_ids':[r.id for r in test.select('id').collect()],'coefficients':list(m.coefficients),'intercept':m.intercept,'r2':r2,'predictions':[r.asDict() for r in pred.select('id','price','prediction').collect()]}

def task3(s):
 d=s.createDataFrame(CREDIT,['client_id','income','credit_score','status','approved']); train,test=split(d)
 pipe=Pipeline(stages=[StringIndexer(inputCol='status',outputCol='status_idx',handleInvalid='keep'),VectorAssembler(inputCols=['income','credit_score','status_idx'],outputCol='features'),LogisticRegression(labelCol='approved',maxIter=10)])
 m=pipe.fit(train); pred=m.transform(test); show(pred,'client_id','approved','probability','prediction'); a=auc(pred,'approved'); print('ROC AUC:',a)
 return {'train_ids':[r.client_id for r in train.select('client_id').collect()],'test_ids':[r.client_id for r in test.select('client_id').collect()],'roc_auc':a,'predictions':[{'id':r.client_id,'label':r.approved,'probability':list(r.probability),'prediction':r.prediction} for r in pred.select('client_id','approved','probability','prediction').collect()]}

def task4(s):
 d=s.createDataFrame(WINE,['id','acidity','volatile_acidity','citric_acid','alcohol','quality']); train,test=split(d)
 assembler=VectorAssembler(inputCols=['acidity','volatile_acidity','citric_acid','alcohol'],outputCol='features'); train=assembler.transform(train); test=assembler.transform(test)
 # Deterministic stratified 2-fold assignment ensures both labels in each fold on this tiny dataset.
 win=Window.partitionBy('quality').orderBy('id'); train=train.withColumn('fold',((F.row_number().over(win)-1)%2).cast('int'))
 for row in train.groupBy('fold','quality').count().orderBy('fold','quality').collect(): print('CV fold:',row)
 rf=RandomForestClassifier(labelCol='quality',seed=42)
 grid=ParamGridBuilder().addGrid(rf.maxDepth,[2,4]).addGrid(rf.numTrees,[5,10]).build()
 cv=CrossValidator(estimator=rf,estimatorParamMaps=grid,evaluator=BinaryClassificationEvaluator(labelCol='quality',metricName='areaUnderROC'),numFolds=2,seed=42,foldCol='fold',parallelism=1)
 model=cv.fit(train); best=model.bestModel; print('CV AUC:',model.avgMetrics); print('Лучшая модель: maxDepth=',best.getOrDefault('maxDepth'),'numTrees=',best.getNumTrees)
 pred=best.transform(test); show(pred,'id','quality','prediction'); test_auc=auc(pred,'quality'); print('Тест ROC AUC:',test_auc)
 return {'train_ids':[r.id for r in train.select('id').collect()],'test_ids':[r.id for r in test.select('id').collect()],'cv_auc':model.avgMetrics,'grid':[{'maxDepth':x[rf.maxDepth],'numTrees':x[rf.numTrees]} for x in grid],'best_depth':best.getOrDefault('maxDepth'),'best_trees':best.getNumTrees,'test_auc':test_auc,'predictions':[r.asDict() for r in pred.select('id','quality','prediction').collect()]}

def task5(s):
 d=s.createDataFrame(CHURN,['client_id','age','contract_type','monthly_charges','churn']); train,test=split(d)
 pipe=Pipeline(stages=[StringIndexer(inputCol='contract_type',outputCol='contract_idx',handleInvalid='keep'),VectorAssembler(inputCols=['age','contract_idx','monthly_charges'],outputCol='features'),GBTClassifier(labelCol='churn',maxIter=10,seed=42)])
 m=pipe.fit(train); pred=m.transform(test); show(pred,'client_id','churn','probability','prediction'); a=auc(pred,'churn'); print('ROC AUC:',a)
 return {'train_ids':[r.client_id for r in train.select('client_id').collect()],'test_ids':[r.client_id for r in test.select('client_id').collect()],'roc_auc':a,'predictions':[{'id':r.client_id,'label':r.churn,'probability':list(r.probability),'prediction':r.prediction} for r in pred.select('client_id','churn','probability','prediction').collect()]}

def main():
 parser=argparse.ArgumentParser(); parser.add_argument('--task',type=int,choices=range(1,6)); parser.add_argument('--out',default='results'); args=parser.parse_args()
 out=Path(args.out); out.mkdir(parents=True,exist_ok=True)
 spark=SparkSession.builder.appName('SparkMLlibIndependentWork').master('local[2]').config('spark.sql.shuffle.partitions','2').getOrCreate(); spark.sparkContext.setLogLevel('ERROR')
 try:
  for n in ([args.task] if args.task else range(1,6)):
   print('\n'+'='*20+' Задание '+str(n)+' '+'='*20,flush=True)
   res=globals()['task'+str(n)](spark); (out/f'task{n}.json').write_text(json.dumps(res,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
 finally: spark.stop()
if __name__=='__main__': main()
