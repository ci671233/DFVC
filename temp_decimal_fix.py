import re

# 파일 읽기
with open('backend/services/chatbot.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Decimal 타입 처리를 위한 import 추가
old_imports = '''import logging
import json
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
import numpy as np'''

new_imports = '''import logging
import json
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
import numpy as np
from decimal import Decimal'''

# 교체 실행
new_content = content.replace(old_imports, new_imports)

# 데이터 변환 로직 수정
old_data_conversion = '''                data_values = [float(row[y_col]) if isinstance(row[y_col], (int, float)) else 0 for row in results[:50]]'''

new_data_conversion = '''                data_values = []
                for row in results[:50]:
                    value = row[y_col]
                    if isinstance(value, (int, float)):
                        data_values.append(float(value))
                    elif isinstance(value, Decimal):
                        data_values.append(float(value))
                    else:
                        data_values.append(0)'''

# 교체 실행
new_content = new_content.replace(old_data_conversion, new_data_conversion)

# 파이차트 데이터 변환도 수정
old_pie_conversion = '''                data_values = [float(row[y_col]) if isinstance(row[y_col], (int, float)) else 0 for row in results[:10]]'''

new_pie_conversion = '''                data_values = []
                for row in results[:10]:
                    value = row[y_col]
                    if isinstance(value, (int, float)):
                        data_values.append(float(value))
                    elif isinstance(value, Decimal):
                        data_values.append(float(value))
                    else:
                        data_values.append(0)'''

# 교체 실행
new_content = new_content.replace(old_pie_conversion, new_pie_conversion)

# 파일 쓰기
with open('backend/services/chatbot.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("Decimal 타입 처리 수정 완료!")
