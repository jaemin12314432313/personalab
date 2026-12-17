# Popup

Popup은 사용자에게 중요한 정보를 전달하거나 사용자의 선택을 요청하기 위해 앱 콘텐츠 앞에 나타나는 모달 형태의 컴포넌트입니다. LINE Design System Popup은 각 OS의 System UI Popup이 아닌 LINE 앱의 커스텀 UI Popup을 의미합니다.

## Anatomy

#### 1. Popup surface area

Popup의 배경영역입니다. 내용의 양에 따라 이 영역의 높이가 달라집니다.

#### 2. Contents area

텍스트(Title, Description), 이미지 등 팝업의 내용이 표기되는 영역입니다.
중앙정렬을 기준으로 하며 이밖에는 팝업의 목적과 용도에 맞게 자유로운 컨텐츠 구성이 가능합니다.

#### 3. Option area (Optional)

Progress Indicator 혹은 pagination 등의 option 요소가 제공될 수 있습니다.

#### 4. Button area

버튼이 배치되는 영역입니다. 팝업을 dismiss할 수 있는 버튼이 꼭 포함되어야 합니다.
Dismiss와 함께 Popup의 과업이 완료되는 경우 하나의 기본 버튼을 사용합니다.(Confirm 등)
버튼이 단순 Dismiss 기능과 별도로 사용자의 승인, 혹은 특정 액션을 포함하는 경우 기본 버튼과 다른 Action 버튼을 제공합니다.

#### 5. Scrim area

Popup 하위로 깔리는 배경 영역 입니다. 어두운 배경을 사용하여 팝업이 강조될 수 있습니다.
OS 특성에 따라 이 영역을 tap 했을 시의 처리 방식은 상이할 수 있습니다.

## Types

팝업 상단은 목적에 따라 커스텀할 수 있는 영역으로 지정하고 있기 때문에 하단 버튼 배치 따라 다음과 같이 타입을 분류하고 있습니다. 팝업 디자인은 light mode(default), dark mode를 지원합니다.

### Vertical button type

- Action 버튼의 강조가 용이한 형태의 팝업입니다.
- Action 버튼은 팝업을 해제할 수 있는 버튼과 함께 제공되어야 합니다. Vertical 2-button과 3-button을 참조하세요.
- 단순 정보성 팝업으로 이미지와 텍스트를 노출하고 선택시 팝업이 즉시 해제되는 단일 버튼을 제공할 수 있습니다.
(vertical 1-button)

### Simple type

- 기본 알럿성 팝업에 주로 사용되는 타입입니다.
- Action 버튼과 팝업을 취소 할 수 있는 버튼을 나란히 제공하거나 단일버튼을 제공합니다.
- Contents 영역에는 간략한 텍스트로 알럿 내용 설명하는 것이 좋습니다.
(vertical 1-button)
- 팝업 목적과 상황에 따라 contents 영역에 이미지나 다른 요소를 포함하여 커스텀 할 수 있습니다.
(e.g. progress bar)

### Do & Don’t

## Promotion popup

- LINE Design System 프로모션 팝업은 사용자가 주목할 수 있도록 대부분 관련 화면 진입 직후 프로모션 내용을 노출하는 용도로 사용됩니다.
- 팝업 surface area의 배경 컬러 및 컨텐츠 영역을 서비스에 맞추어 커스텀 할 수 있습니다.
- 팝업에서는 프로모션 관련 정보를 간략하지만 최대한 효과적인 메시지로 제공하되 상세 정보를 확인할 수 있는 페이지로의 딥링크 버튼을 강조해서 제공할 수 있습니다.
- 팝업 해제가 가능한 close 버튼을 나머지 LINE Design System 팝업 경험과 일치하도록 최하단에 제공하는 것을 권장합니다.

## Action

Popup의 액션은 컨텐츠 영역에 표기되는 내용이나 액션 버튼의 레이블으로 표시되며 선택해야 하는 액션에 대해 사용자가 명확하게 인지할 수 있어야 합니다.

### Action button arrangement

| Affirmative actions | Affirmative action은 앱에서 또는 사용자가 이루고자 하는 액션입니다. 이 액션 버튼을 선택하면 팝업에 명시된 내용의 프로세스가 계속됩니다.
팝업을 해제하는 취소 버튼과 함께 제공되는 경우가 대부분이며 취소 버튼의 우측 또는 상단에 배치됩니다.
상황에 따라 ‘삭제’ 또는 ‘나가기’와 같은 destructive 액션이 affirmative action에 포함될 수 있습니다.
| Dismissive actions | Dismissive action은 팝업을 해제, 취소하는 액션입니다. 이 액션 버튼을 선택하면 팝업이 노출되기 전 화면으로 복귀시키거나 프로세스의 이전 단계로 되돌립니다.
이 버튼은 affirmative action의 좌측 또는 하단에 배치됩니다.

### Action button labels

Popup 액션 버튼에 표기되는 레이블은 사용자가 특정 액션을 오해 없이 확정할 수 있도록 돕는 역할을 해야합니다. 따라서 버튼의 레이블은 기능에 대한 명확한 인지가 가능하도록 적용되는 것이 중요합니다.

| Checklist | 
| Label은 최대한 짧고 간결하게, 가능한 1-2 단어 이내로 사용합니다 | 
| 액션을 실행하는 버튼에는 구체적인 action-oriented 문구를 사용합니다. | 
| LINE Messenger 앱 내 같거나 유사한 기능인 경우 일관된 레이블을 사용하세요. | 
| LINE은 글로벌 앱이기 때문에 다국어 적용에 문제가 없도록 충분한 공간 확보를 고려해야 합니다. | 

### Do & Don’t

## Usage

### Profile

Popup 컨텐츠영역에 profile을 적용한 예시입니다.

### Pagination

Popup 컨텐츠영역에 pagination을 적용하여 컨텐츠를 swipe 할 수 있습니다.

### Rating

Popup 컨텐츠영역에 별점을 받을 수 있는 UI 요소를 적용할 수 있습니다.

### Input

Popup 컨텐츠영역에 입력을 할 수 있는 UI 요소를 적용할 수 있습니다.

### Scroll

- Popup 내용이 길 경우 컨텐츠 영역을 스크롤 할 수 있습니다.
- 스크롤 시 버튼 영역을 제외한 Popup 내 모든 영역이 스크롤 됩니다.

## Placement

### One button

Portrait 모드와 동일합니다.

### Two buttons - Horizontal buttons

Portrait 모드와 동일합니다.

### Two buttons - Vertical buttons

- Landscape 모드로 전환시 버튼 레이아웃은 portrait 모드와 동일합니다.
- 단 popup의 surface area가 최대 높이 값을 초과하는 경우 버튼 레이아웃은 변경됩니다.

### Three buttons

- Landscape 모드로 전환시 버튼 레이아웃은 portrait 모드와 동일합니다.
- 단 popup의 surface area가 최대 높이 값을 초과하는 경우 버튼 레이아웃은 변경됩니다.