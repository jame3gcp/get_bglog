# End Date 날짜 선택 문제 분석

## 문제 상황
- End Date 입력 필드는 찾았음 (ID 사용)
- 입력 필드를 클릭했지만 캘린더가 열리지 않음
- Start Date는 정상 작동 (캘린더 열림 확인됨)

## 확인이 필요한 부분

### 1. **Start Date 캘린더가 완전히 닫혔는지 확인**
   - 현재 코드: `await asyncio.sleep(2)` 만 대기
   - 문제: Start Date 캘린더가 아직 열려있으면 End Date 캘린더가 열리지 않을 수 있음
   - 확인 방법: Start Date 선택 후 캘린더가 실제로 닫혔는지 확인하는 로직 추가 필요

### 2. **End Date 입력 필드 클릭 방법**
   - 현재: `await date_input.click()` 사용
   - 문제: readonly 필드이므로 클릭이 제대로 동작하지 않을 수 있음
   - 확인 방법: 
     - JavaScript로 직접 클릭 시도
     - 캘린더 아이콘을 더 정확하게 찾기
     - 입력 필드의 부모 요소 클릭 시도

### 3. **캘린더 아이콘 찾기 로직**
   - 현재: 부모 요소에서 `svg.date-input-control-icon` 찾기
   - 문제: End Date의 아이콘이 다른 위치에 있을 수 있음
   - 확인 방법:
     - 입력 필드의 형제 요소에서 찾기
     - 입력 필드의 다음 요소(sibling) 찾기
     - 더 넓은 범위에서 아이콘 검색

### 4. **캘린더 열림 확인 로직**
   - 현재: `wait_for_selector`로 2초 대기
   - 문제: End Date 캘린더가 더 오래 걸릴 수 있음
   - 확인 방법:
     - 타임아웃 증가
     - 더 많은 selector 시도
     - 캘린더가 열리는 이벤트 대기

### 5. **JavaScript로 직접 캘린더 열기**
   - 현재: 입력 필드 클릭만 시도
   - 문제: readonly 필드이므로 이벤트가 발생하지 않을 수 있음
   - 확인 방법:
     - JavaScript로 `focus()` 이벤트 발생
     - JavaScript로 `click()` 이벤트 발생
     - 입력 필드의 `onclick` 이벤트 직접 호출

## 권장 수정 사항

### 우선순위 1: Start Date 캘린더 완전히 닫기 확인
```python
# Start Date 선택 후
# 캘린더가 완전히 닫혔는지 확인
while True:
    calendar = await self.page.query_selector('.DayPicker, .date-input-calendar')
    if not calendar:
        break
    await self.page.keyboard.press('Escape')
    await asyncio.sleep(0.5)
```

### 우선순위 2: JavaScript로 End Date 입력 필드 클릭
```python
# readonly 필드인 경우 JavaScript로 직접 클릭
await date_input.evaluate('input => {
    input.focus();
    input.click();
    // 또는 부모 요소의 클릭 이벤트 발생
    const event = new MouseEvent("click", { bubbles: true });
    input.dispatchEvent(event);
}')
```

### 우선순위 3: 캘린더 아이콘 찾기 개선
```python
# 입력 필드의 형제 요소에서 아이콘 찾기
icon = await date_input.evaluate_handle('input => {
    // 다음 형제 요소
    let next = input.nextElementSibling;
    if (next && next.tagName === "SVG") return next;
    
    // 부모의 자식 요소 중 아이콘
    let parent = input.parentElement;
    if (parent) {
        let icon = parent.querySelector("svg, .date-input-control-icon");
        if (icon) return icon;
    }
    return null;
}')
```

### 우선순위 4: 더 긴 대기 시간 및 재시도
```python
# 캘린더 열림 확인 타임아웃 증가
calendar = await self.page.wait_for_selector('.DayPicker', timeout=5000, state='visible')
```

## 디버깅을 위한 추가 로깅
- End Date 입력 필드의 실제 속성 (readonly, disabled 등)
- 캘린더 아이콘 찾기 성공/실패 여부
- JavaScript 클릭 시도 결과
- 캘린더 열림 확인 시도 결과

