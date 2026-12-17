# Popup

팝업은 사용자의 특정 액션에 중요도 높은 피드백을 주거나 사용자의 확인을 받는데 사용하는 컴포넌트입니다.

## Anatomy

- Image Area (Optional)
- Close Button (Optional)
- Title (Optional)
- Description (Optional)
- Additional Item Area (Optional)
- Button Area (Optional)

## Element Patterns and Types

요소의 패턴에 따라 Text Popup, Avatar Popup, Image Popup, Full Image Popup의 4가지의 팝업을 제공합니다.

| Element Pattern | Description
| Text Popup | 기본 Alert 팝업으로 사용자의 확인이 중요한 경우 사용합니다. 
| Avatar Popup | 아바타 이미지가 있는 팝업으로 주로 OA 계정 추가 등에 사용합니다. 
| Image Popup | 2가지 비율의 이미지와 타이틀, 텍스트를 함께 사용할 수 있는 팝업으로 액션의 결과를 피드백하거나 확인을 받는데 사용합니다.
가로형 4:3, 16:9 이미지를 사용할 수 있습니다.
| Promotion Popup | 버튼 영역 외 모든 영역을 이미지로 제공하는 팝업으로 주로 광고 이미지를 제공할 때 사용합니다.
4가지 이미지 비율을 사용합니다.
가로형 4:3, 16:9, 1:1, 세로형 4:3이미지를 사용할 수 있습니다.

### Child Elements
Header

헤더영역에서 닫기 아이콘 버튼을 선택하여 사용할 수 있습니다.
닫기 아이콘 버튼 사용은 팝업 버튼 종료를 어렵게 만들기 때문에 사용에 유의해야합니다.
닫기 버튼의 컬러는 임의로 변경하여 사용할 수 있습니다.
Image Option

4가지의 이미지 비율을 제공하며 세로형 4:3, 1:1 은 Promotion Popup에서만 사용할 수 있습니다.
이미지는 라이브러리 파일에 포함된 가이드 라인을 벗어나지 않게 제작하는 것을 권장합니다.

| Patterns | Horizontal 16:9 | Horizontal 4:3 | 1:1 | Vertical 4:3
| Image Popup | O | O | X | X
| Promotion Popup | O | O | O | O
Title & Description

타이틀과 디스크립션은 두 가지 사이즈로 제공합니다.
기본 값은 Medium이며 타이틀을 강조해야하는 경우 Large 사이즈를 사용합니다.
Additional Items

이미지, 텍스트 및 버튼과 같은 기본 요소 외에 팝업에서 사용할 수 있는 추가 요소를 사용할 수 있습니다.
추가 요소를 사용하는 경우 각 요소의 동작 방식에 맞춰 작동합니다.
Button Area
버튼 영역에 세로형, 가로형 버튼을 선택하여 사용할 수 있습니다.
세로형 버튼의 주목도가 더 높으며 팝업의 콘텐츠가 많은 경우 세로형 사용을 권장합니다.
간단한 팝업인 경우 가로형 버튼 사용을 권장합니다.
Vertical Buttons

| Element Pattern | Description
| Primary Button Only | 단순한 확인과 같은 한 가지의 액션만 있는 경우 사용합니다.
| Primary + Outlined Button | Secondary Action을 강조하기 위해 사용합니다.
| Primary + Ghost Button | 두 개의 버튼을 사용하는 경우 Primary 버튼을 더 강조하고 싶을 때 사용합니다.
| Primary + Secondary + Tertiary Button | 3개 버튼 사용은 권장하지 않습니다.
꼭 필요한 경우에만 사용을 고려해주세요.
Horizontal Buttons

| Element Pattern | Description
| Primary Button Only | 단순한 확인과 같은 한 가지의 액션만 있는 경우 사용합니다.
| Ghost Primary + Secondary | 두 가지 옵션이 있는 경우 사용합니다.
Primary 액션을 특별히 강조할 필요가 없는 경우 사용합니다.
| Contained Primary + Secondary | 두 가지 옵션이 있는 경우 사용합니다.
Primary 액션을 특별히 강조할 필요가 있는 경우 사용합니다.

## Behavior

### Appear / Disappear

### Scroll Area

콘텐츠가 최대 높이 또는 설정 높이 보다 길어지는 경우 상단 영역은 자동으로 스크롤영역이 됩니다.
추가 아이템별 스크롤 예시

## Design Specs

### Resizing

|  | Element | Description
| 1 | Fixed Width | 
- Fixed Width: 288px
- 가로 값을 변경할 수 없습니다.

| 2 | Auto Height | 
- 콘텐츠 및 이미지 비율에 따라 변경되는 높이값으로 임의로 변경할 수 없습니다.
- 최대 높이 값은 504px로 높이 값이 초과되지 않게 주의합니다.

- LIFF 사용 시, 472px 이상의 팝업은 작은 디바이스(iPhone SE)에서 LIFF 닫기 버튼과 중복될 수 있습니다.
- 최대 높이 값을 벗어나는 경우 상단 영역은 스크롤됩니다.

- 길이가 길어지는 경우, 바텀 시트 사용을 권장합니다.

### Placement

팝업은 기본 값으로 디바이스의 가운데 위치합니다.
좌·우 값(x축)위치는 변경 할 수 없으며 상·하 위치는 변경할 수 있습니다.

### Styles

|  | Element | Properties
| 1 | Container | 
- Width: Fixed, 288px
- Height: Auto

- Max-height: 504px

- Background Color: Changeable

- Default: ldsg-color-white

| 2 | Close Button (Optional) | 
- Color: Changeable

- Default: ldsg-color-gray-900

| 3 | Image Area | 
- Background Fill: Changeable

- Default: None

- Provided Size

- 16:9 - W 288px, H 162px
- 4:3 - W 288px, H 162px
- 1:1 - W 288px, H 288px
- 3:4 - W 288px, H 384px

| 4 | Title | Medium (Default)
- Font: Unchangeable

- Value: ldsg-typography-title-m-200

- Color: Changeable

- Default: ldsg-color-black

Large
- Font: Unchangeable

- Value: ldsg-typography-title-l-200

- Color: Changeable

- Default: ldsg-color-black

| 5 | Description | Medium (Default)
- Font: Unchangeable

- Value: ldsg-text-s-100

- Color: Changeable

- Default: ldsg-gray-500

Large
- Font: Unchangeable

- Value: ldsg-text-m-100

- Color: Changeable

- Default: ldsg-gray-500

| 6 | Additional Items | 
- 각 항목의 규칙을 따릅니다.

| 7 | Button Area | 
- 버튼의 규칙을 따릅니다.

### Additional Items

|  | Element | Properties
| 1 | Page Indicator | 
- Ppage indicator의 규칙을 따릅니다. (TBD)

| 2 | Link Text | 
- Color: Unchangeable

- Default: ldsg-color-role-link

- Font: Changeable

- Default: ldsg-text-xs-100

| 3 | Checkbox | 
- Checkbox의 규칙을 따릅니다.
- Font: Changeable

- Default: ldsg-typography-text-s-100

- Font Color: Changeable

- Default: ldsg-color-black