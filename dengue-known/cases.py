"""Counts of dengue records of six capitals, by date of first symptoms, notification and typing. Writes cases/<year>.csv.

pip install duckdb
python cases.py    about 7 minutes. Reads eight columns of the national files over the network, one file at a time
"""
import os
import duckdb

FILE = "https://nbg1.your-objectstorage.com/pysus/public/data/ftp/sinan/DENG/{0}/_/BR/DENGBR{1:02}.parquet"
CITIES = {"330455": "Rio de Janeiro", "355030": "São Paulo", "310620": "Belo Horizonte", "530010": "Brasília", "230440": "Fortaleza", "130260": "Manaus"}
YEARS = range(2014, 2027)
DATE = "try_strptime(regexp_replace({0}, '[^0-9]', '', 'g'), '%Y%m%d')::date"

if __name__ == "__main__":
    os.makedirs("cases", exist_ok=True)
    db = duckdb.connect()
    db.sql("install httpfs; load httpfs; set threads=2; set memory_limit='1500MB'")
    for year in YEARS:
        name = f"cases/{year}.csv"
        if os.path.exists(name):
            continue
        db.sql(f"""copy (
            select left(ID_MN_RESI, 6) as city, {DATE.format('DT_SIN_PRI')} as onset, {DATE.format('DT_NOTIFIC')} as notified,
                   {DATE.format('DT_DIGITA')} as typed, left(ID_MUNICIP, 6) = left(ID_MN_RESI, 6) as same_city, trim(CLASSI_FIN) as class, trim(TP_SISTEMA) as system, count(*) as n
            from read_parquet('{FILE.format(year, year % 100)}') where left(ID_MN_RESI, 6) in {tuple(CITIES)}
            group by all order by all) to '{name}.part' (header, format csv)""")
        os.replace(name + ".part", name)
        print(year, db.sql(f"select sum(n), count(typed) filter(typed is not null) from '{name}'").fetchall(), flush=True)
    print("ALL READ")
