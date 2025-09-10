import re

# 파일 읽기
with open('frontend/components/DataChart.tsx', 'r', encoding='utf-8') as f:
    content = f.read()

# config.title 접근을 안전하게 수정
old_title_access = '        text: config.title,'

new_title_access = '        text: config?.title || "차트",'

# 교체 실행
new_content = content.replace(old_title_access, new_title_access)

# config.description 접근도 안전하게 수정
old_description_access = '        description: config.description'

new_description_access = '        description: config?.description || ""'

# 교체 실행
new_content = new_content.replace(old_description_access, new_description_access)

# config.x_axis, config.y_axis 접근도 안전하게 수정
old_x_axis_access = '    const xAxis = config.x_axis'
new_x_axis_access = '    const xAxis = config?.x_axis'

old_y_axis_access = '    const yAxis = config.y_axis'
new_y_axis_access = '    const yAxis = config?.y_axis'

# 교체 실행
new_content = new_content.replace(old_x_axis_access, new_x_axis_access)
new_content = new_content.replace(old_y_axis_access, new_y_axis_access)

# 파일 쓰기
with open('frontend/components/DataChart.tsx', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("DataChart 안전한 접근으로 수정 완료!")
