# 飲料店排班系統（Python / Flask）

## 功能
員工填意願、自動排班、老闆拖拉（手機用點選）調整、公布班表、週工時查詢。

## 執行
1. 安裝 Python 3.10 以上
2. Windows 雙擊 `run.bat`；其他系統執行 `pip install -r requirements.txt` 和 `python app.py`
3. 瀏覽器開 http://127.0.0.1:5000

測試帳號：老闆密碼 1234；員工密碼見 `staff.example.csv`。

## 設定
- 員工：第一次執行後編輯 `staff.csv`
- 國定假日：`holidays.txt`，一行一個日期
- 班次與人力：`scheduler.py` 最上面

## 限制
僅供課程展示：未做 HTTPS、密碼嘗試次數限制；不檢查例假；時數依班表計算，非打卡紀錄。
