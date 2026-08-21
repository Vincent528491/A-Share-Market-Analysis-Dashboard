import akshare as ak
import pandas as pd
import time
from datetime import datetime, timedelta

# ---------------------- 1. 配置全局参数 ----------------------
# 自动计算近3年的起止日期（格式：YYYYMMDD，适配akshare接口要求）
end_date = datetime.today().strftime("%Y%m%d")
start_date = (datetime.today() - timedelta(days=3*365)).strftime("%Y%m%d")
index_code = "000300"  # 沪深300指数代码

# ---------------------- 2. 获取沪深300最新成分股列表 ----------------------
print("正在获取沪深300成分股列表...")
index_stocks_df = ak.index_stock_cons(symbol=index_code)

# 重命名字段为英文，符合数据库命名规范
index_stocks_df = index_stocks_df.rename(columns={
    "品种代码": "stock_code",
    "品种名称": "stock_name",
    "纳入日期": "include_date"
})
print(f"✅ 共获取到 {len(index_stocks_df)} 只沪深300成分股")

# ---------------------- 3. 批量拉取个股日频行情数据 ----------------------
all_stock_data = []
total_stock = len(index_stocks_df)

for idx, row in index_stocks_df.iterrows():
    stock_code = row["stock_code"]
    stock_name = row["stock_name"]
    print(f"正在拉取 {stock_name} ({stock_code}) | 进度 {idx+1}/{total_stock}")
    
    try:
        # 拉取前复权日K线数据（前复权消除了分红送股的影响，走势更真实）
        stock_df = ak.stock_zh_a_hist(
            symbol=stock_code,
            period="daily",
            start_date=start_date,
            end_date=end_date,
            adjust="qfq"
        )
        
        # 给每条行情补充股票代码和名称，方便后续合并
        stock_df["stock_code"] = stock_code
        stock_df["stock_name"] = stock_name
        
        all_stock_data.append(stock_df)
        # 加0.3秒延时，避免请求过快被接口限制
        time.sleep(0.3)
        
    except Exception as e:
        print(f"❌ 拉取 {stock_code} 失败: {e}")
        continue

# 把所有股票的数据合并成一张大表
full_df = pd.concat(all_stock_data, ignore_index=True)

# ---------------------- 4. 基础数据清洗 ----------------------
print("\n正在进行数据清洗...")
# 1. 重命名字段为英文（数据库标准格式）
full_df = full_df.rename(columns={
    "日期": "trade_date",
    "开盘": "open_price",
    "收盘": "close_price",
    "最高": "high_price",
    "最低": "low_price",
    "成交量": "volume",
    "成交额": "amount",
    "振幅": "amplitude",
    "涨跌幅": "pct_change",
    "涨跌额": "change_amount",
    "换手率": "turnover_rate"
})

# 2. 统一日期格式
full_df["trade_date"] = pd.to_datetime(full_df["trade_date"])

# 3. 删除收盘价、成交量为空的异常行（停牌/无效数据）
full_df = full_df.dropna(subset=["close_price", "volume"])

# 4. 按股票代码+日期排序，保证数据有序
full_df = full_df.sort_values(["stock_code", "trade_date"]).reset_index(drop=True)

# ---------------------- 5. 保存数据并验证 ----------------------
# 保存为CSV文件，先验证数据是否正常
full_df.to_csv("hs300_daily_data.csv", index=False, encoding="utf-8-sig")

print(f"\n🎉 数据采集完成！")
print(f"总数据量：{len(full_df)} 条日频行情记录")
print(f"时间范围：{full_df['trade_date'].min().date()} 至 {full_df['trade_date'].max().date()}")
print(f"覆盖股票数：{full_df['stock_code'].nunique()} 只")
print("数据已保存为 hs300_daily_data.csv")
