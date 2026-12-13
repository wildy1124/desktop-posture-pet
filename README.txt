Desktop Posture Pet — Windows x64 測試版打包

注意：這是原始碼和打包工具，不是已建立的 EXE。請在 Windows 電腦執行打包。
此版基於先前的 pet_activity_demo.py，包含桌寵、設定、攝影機預覽和鍵鼠活動偵測，
不包含姿勢偵測。macOS 的崩潰、視窗分組問題沒有在本包中被宣稱解決。
Windows 尚未實測；可在打包後測試。

一、打包準備
- Windows x64 電腦；團隊預計使用 Windows 10/11，仍需實測確認。
- 64-bit Python 3.14（包含 Python Launcher）；如無，請從 python.org 安裝。
- 打包需要連線下載套件，並需要足夠磁碟空間；產生的程式不需要網路。
- 建議解壓到一般有寫入權限的資料夾，不要在 ZIP 內直接執行。

二、打包步驟
1. 完整解壓 ZIP，保留 main.py、build.bat 和 assets 資料夾。
2. 雙擊 build.bat。第一次會下載 PySide6 6.12.0、pynput 1.8.2 和 PyInstaller 6.22.3。
3. 等待顯示 Build complete。成品位於 dist\DesktopPosturePet.exe。
4. 如出錯，請拍下命令視窗的錯誤與前後文字，勿只截最後一行。

三、測試
1. 啟動 dist\DesktopPosturePet.exe；桌寵應出現在畫面中央。
2. 開啟設定，先測「測試提醒」。
3. 選攝影機並按「開始預覽」。Windows 如提示權限，允許使用。
4. 點「開始偵測」，在另一個程式測試鍵盤輸入和滑鼠移動；回來查看狀態。
   活動後約 3 秒會顯示「暫無活動」，因此回來時可先移動滑鼠確認。
5. 測試切換程式時桌寵是否留在上層，以及視窗能否在系統切換介面中找到。

輸入偵測只用於活動狀態，不設計為保存按鍵內容或滑鼠詳細資料。
關閉設定後偵測持續，直到在設定停止或結束桌寵。測試提醒不是實際姿勢判斷。
此測試程式未簽署，Windows SmartScreen 可能提出警告；若發生請截圖並先確認。
