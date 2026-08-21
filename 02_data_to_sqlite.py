import pandas as pd
import sqlite3
import os

# ---------------------- 配置 ----------------------
csv_file = "../原始数据/hs300_daily_data.csv"
db_file = "a_share_analysis.db"  # SQLite数据库文件

# ---------------------- 1. 读取并校验CSV数据 ----------------------
print("正在读取CSV数据...")
if not os.path.exists(csv_file):
    print(f"❌ 找不到文件 {csv_file}，请确认文件在当前目录")
    exit()

df = pd.read_csv(csv_file)
print(f"✅ 读取成功，共 {len(df)} 条行情数据")
print(f"覆盖股票：{df['stock_code'].nunique()} 只")

# ---------------------- 2. 拆分为维度表和事实表 ----------------------
# 维度表：股票基础信息（去重）
stock_info_df = df[["stock_code", "stock_name", "industry"]].drop_duplicates(subset=["stock_code"]).reset_index(drop=True)

# 事实表：每日行情（只保留数值字段，减少冗余）
stock_daily_df = df[["stock_code", "trade_date", "open_price", "close_price",
                     "high_price", "low_price", "volume", "amount",
                     "pct_change", "turnover_rate"]].copy()

# ---------------------- 3. 连接SQLite并建表 ----------------------
print("\n正在创建SQLite数据库并建表...")
conn = sqlite3.connect(db_file)
cursor = conn.cursor()

# 开启外键约束
cursor.execute("PRAGMA foreign_keys = ON;")

# 创建股票信息维度表
create_stock_info_sql = """
CREATE TABLE IF NOT EXISTS stock_info (
    stock_code TEXT PRIMARY KEY,
    stock_name TEXT NOT NULL,
    industry TEXT NOT NULL
);
"""
cursor.execute(create_stock_info_sql)

# 创建行情事实表（联合主键：股票代码+交易日）
create_stock_daily_sql = """
CREATE TABLE IF NOT EXISTS stock_daily (
    stock_code TEXT NOT NULL,
    trade_date TEXT NOT NULL,
    open_price REAL,
    close_price REAL,
    high_price REAL,
    low_price REAL,
    volume INTEGER,
    amount REAL,
    pct_change REAL,
    turnover_rate REAL,
    PRIMARY KEY (stock_code, trade_date),
    FOREIGN KEY (stock_code) REFERENCES stock_info(stock_code)
);
"""
cursor.execute(create_stock_daily_sql)

# 创建索引，提升查询速度（数仓常规优化）
cursor.execute("CREATE INDEX IF NOT EXISTS idx_trade_date ON stock_daily(trade_date);")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_industry ON stock_info(industry);")

conn.commit()
print("✅ 数据表创建完成")

# ---------------------- 4. 写入数据 ----------------------
print("\n正在写入数据...")
# 写入维度表
stock_info_df.to_sql("stock_info", conn, if_exists="append", index=False)
# 写入事实表
stock_daily_df.to_sql("stock_daily", conn, if_exists="append", index=False)

conn.commit()
print(f"✅ 写入完成：")
print(f"   stock_info 维度表：{len(stock_info_df)} 条")
print(f"   stock_daily 事实表：{len(stock_daily_df)} 条")

# ---------------------- 5. 验证数据 ----------------------
print("\n正在验证数据...")
# 查询数据时间范围
date_range = pd.read_sql("""
SELECT MIN(trade_date) as min_date, MAX(trade_date) as max_date, COUNT(*) as total_rows
FROM stock_daily;
""", conn)
print(f"数据时间范围：{date_range.iloc[0]['min_date']} 至 {date_range.iloc[0]['max_date']}")
print(f"总行情记录数：{date_range.iloc[0]['total_rows']}")

# 关库连接
conn.close()
print(f"\n🎉 数据库已生成：{db_file}")
print("接下来可以编写SQL查询进行分析了")