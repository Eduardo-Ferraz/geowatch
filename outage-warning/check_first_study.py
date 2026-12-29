"""My daily totals of 2026 against the first study, five core areas of Santo André. Needs duckdb. Run in the folder of p26.parquet and of the first study (fonte/)."""
import csv,duckdb
db=duckdb.connect(); db.execute("SET threads=2; SET memory_limit='1GB'")
mine={str(d):v for d,v in db.execute("""WITH x AS (SELECT DISTINCT * FROM read_parquet('p26.parquet') WHERE CodConjUnidadeConsumidora IN (12973,12874,12987,13000,12866) AND DscFatoGeradorTipo='Não Programada')
 SELECT CAST(DatInicioInterrupcao AS DATE) d, sum(CAST(QtdConsumidoresAfetados AS DOUBLE)*date_diff('second',CAST(DatInicioInterrupcao AS TIMESTAMP),CAST(DatFimInterrupcao AS TIMESTAMP))/3600) FROM x GROUP BY d""").fetchall()}
n=bad=0
for r in csv.DictReader(open('fonte/results/test_2026_daily_predictions.csv')):
    a=float(r['core5_chi_total']); b=mine.get(r['date'],0); n+=1; bad+=abs(a-b)>1
print(n,'dias; diferentes:',bad)
