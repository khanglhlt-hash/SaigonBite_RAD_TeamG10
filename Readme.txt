========================================================================
SAIGONBITE OFDH - ONLINE FOOD DELIVERY HUB PLATFORM (TEAM G10)
Mon hoc: Requirements Analysis & Design (RAD) - Final Submission (Sprint 3)
========================================================================
1. THANH VIEN NHOM (TEAM G10):
   - Nguyen Phan Anh Tuan (524H0135) - Team Leader, SM Sprint 1, UC #3 (Ordering), UC #14 (Catalog)
   - Nguyen Duy Khang     (524H0017) - Data/Backend Lead, SM Sprint 2, UC #1, UC #8 (including UC #9 stock-out)
   - Vo Khoi Nguyen       (524H0114) - UI/UX & QA Lead, SM Sprint 3, UC #10 (Delivery/COD), UC #16 (Reporting)

2. LIEN KET NGUON (TAG & DELIVERABLES):
   - GitHub Repository (Tag v2.0-final): https://github.com/khanglhlt-hash/SaigonBite_RAD_TeamG10/releases/tag/v2.0-final
   - Figma Prototype (Design System + 6 UCs): https://www.figma.com/design/RzZRolbocvIcXnG5QvLWye/SaigonBite-OFDH---Team-G10?node-id=0-1&t=zXpplArRZA4cJD8P-1
   - Final Demonstration Video (~15 mins):    https://drive.google.com/file/d/1SgD1ATQV92RGzHLCWlyX1xmz2rg6g6fi/view?usp=sharing

3. CHAY NHANH TU MAY SACH (1 LENH - Windows PowerShell):
   python -m pip install -r Source_Code/requirements.txt; python Database_SQL/reset_db.py; python Source_Code/app.py
   Truy cap: http://127.0.0.1:5000
   Luu y:   Chay che do Busy-Kitchen demo: python Database_SQL/reset_db.py --busy
            Ma OTP gia lap cho Local Customer: 123456 (in ra console).

4. CHAY BO KIEM THU TU DONG (PYTEST - DU 6 USE CASES):
   $env:PYTHONPATH="Source_Code"; python -m pytest Source_Code/tests -v