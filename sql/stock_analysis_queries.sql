/*
A股行情分析SQL查询脚本
覆盖：基础查询、聚合统计、JOIN关联、窗口函数、子查询
*/

-- ==============================================
-- 1. 基础查询：数据概览
-- ==============================================

-- 查看所有股票及所属行业
SELECT * FROM stock_info;

-- 查询单只股票（如贵州茅台）的全部行情数据
SELECT * FROM stock_daily 
WHERE stock_code = '600519'
ORDER BY trade_date DESC;

-- 统计全市场数据时间跨度
SELECT 
    MIN(trade_date) AS 最早交易日,
    MAX(trade_date) AS 最新交易日,
    COUNT(DISTINCT trade_date) AS 交易日总数,
    COUNT(DISTINCT stock_code) AS 股票数量
FROM stock_daily;

-- ==============================================
-- 2. 聚合统计：GROUP BY 应用
-- ==============================================

-- 【业务场景】计算每只股票近30日平均成交量
SELECT 
    s.stock_code,
    s.stock_name,
    AVG(d.volume) AS avg_volume_30d
FROM stock_daily d
JOIN stock_info s ON d.stock_code = s.stock_code
WHERE d.trade_date >= DATE('now', '-30 day')
GROUP BY s.stock_code, s.stock_name
ORDER BY avg_volume_30d DESC;

-- 【业务场景】统计各行业的日均涨跌幅和总成交额
SELECT 
    s.industry,
    COUNT(DISTINCT s.stock_code) AS stock_count,
    AVG(d.pct_change) AS avg_daily_pct,
    SUM(d.amount) AS total_amount
FROM stock_daily d
JOIN stock_info s ON d.stock_code = s.stock_code
WHERE d.trade_date >= DATE('now', '-30 day')
GROUP BY s.industry
ORDER BY avg_daily_pct DESC;

-- ==============================================
-- 3. TOP N 查询：排序与筛选
-- ==============================================

-- 【业务场景】筛选近5日涨幅前10的股票
SELECT 
    s.stock_name,
    s.industry,
    SUM(d.pct_change) AS total_pct_5d
FROM stock_daily d
JOIN stock_info s ON d.stock_code = s.stock_code
WHERE d.trade_date >= DATE('now', '-5 day')
GROUP BY s.stock_code, s.stock_name, s.industry
ORDER BY total_pct_5d DESC
LIMIT 10;

-- 【业务场景】个股历史总成交量TOP10
SELECT 
    s.stock_name,
    s.industry,
    SUM(d.volume) AS total_volume
FROM stock_daily d
JOIN stock_info s ON d.stock_code = s.stock_code
GROUP BY s.stock_code, s.stock_name, s.industry
ORDER BY total_volume DESC
LIMIT 10;

-- ==============================================
-- 4. 窗口函数：进阶分析（面试高频考点）
-- ==============================================

-- 【业务场景】计算每只股票每日成交量的环比变化
SELECT 
    trade_date,
    stock_code,
    volume,
    LAG(volume, 1) OVER (PARTITION BY stock_code ORDER BY trade_date) AS prev_day_volume,
    ROUND((volume - LAG(volume, 1) OVER (PARTITION BY stock_code ORDER BY trade_date)) * 1.0
          / LAG(volume, 1) OVER (PARTITION BY stock_code ORDER BY trade_date) * 100, 2) AS volume_change_pct
FROM stock_daily
WHERE stock_code = '600519'
ORDER BY trade_date DESC;

-- 子查询
SELECT 
    trade_date,
    stock_code,
    volume,
    prev_day_volume,
    ROUND((volume - prev_day_volume) * 1.0
          / prev_day_volume * 100, 2) AS volume_change_pct
FROM (
    SELECT
        trade_date,
        stock_code,
        volume,
        LAG(volume, 1) OVER (PARTITION BY stock_code ORDER BY trade_date) AS prev_day_volume
    FROM stock_daily
    WHERE stock_code = '600519'
) t
ORDER BY trade_date DESC;

-- 【业务场景】各行业内每日涨幅排名（RANK窗口函数）
SELECT 
    d.trade_date,
    s.industry,
    s.stock_name,
    d.pct_change,
    RANK() OVER (PARTITION BY d.trade_date, s.industry ORDER BY d.pct_change DESC) AS industry_rank
FROM stock_daily d
JOIN stock_info s ON d.stock_code = s.stock_code
WHERE d.trade_date = (SELECT MAX(trade_date) FROM stock_daily)
ORDER BY s.industry, industry_rank;

-- 【业务场景】计算每只股票的累计涨跌幅（滚动窗口）
SELECT 
    trade_date,
    stock_code,
    close_price,
    SUM(pct_change) OVER (PARTITION BY stock_code ORDER BY trade_date) AS cumulative_pct
FROM stock_daily
WHERE stock_code = '000001'
ORDER BY trade_date DESC;

-- ==============================================
-- 5. 子查询：复杂条件筛选
-- ==============================================

-- 【业务场景】筛选近30日日均成交量高于全市场均值的股票
SELECT 
    s.stock_name,
    s.industry,
    t.avg_volume
FROM (
    SELECT stock_code, AVG(volume) AS avg_volume
    FROM stock_daily
    WHERE trade_date >= DATE('now', '-30 day')
    GROUP BY stock_code
) t
JOIN stock_info s ON t.stock_code = s.stock_code
WHERE t.avg_volume > (
    SELECT AVG(volume) 
    FROM stock_daily
    WHERE trade_date >= DATE('now', '-30 day')
)
ORDER BY t.avg_volume DESC;

-- 【业务场景】找出每个行业中成交额最高的股票
SELECT 
    s.industry,
    s.stock_name,
    t.total_amount
FROM (
    SELECT 
        d.stock_code,
        SUM(d.amount) AS total_amount,
        ROW_NUMBER() OVER (PARTITION BY industry ORDER BY SUM(d.amount) DESC) AS rn
    FROM stock_daily d
    JOIN stock_info s ON d.stock_code = s.stock_code
    GROUP BY d.stock_code, industry
) t
JOIN stock_info s ON t.stock_code = s.stock_code
WHERE t.rn = 1
ORDER BY t.total_amount DESC;
