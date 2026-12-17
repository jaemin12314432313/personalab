# Pulldown Menu

Pulldown 또는 아이콘 버튼 등의 컴포넌트와 함께 사용되며 최상단 레이어에서 선택 항목을 리스트로 제공합니다.

## Anatomy

- Container
- Title (Optional)
- Pulldown List Item
- Left Item (Optional)
- Text
- Divider (Optional)
- Right Item (Optional)

## Element Patterns and Types

| Element Pattern | Text Only | Side Items | Left Item | Right Item | 
| States | Enabled | Disabled |  |  | 
| Title | True (Default) | False |  |  | 
| Left Item (Left) | Avatar | Icon | Slot |  | 
| Right Item (Right) | Arrow | Arrow + Text | Text | Icon | Slot
| Divider | True | False (Default) |  |  | 

### Pulldown List Item Patterns

좌·우 아이템의 유무와 타입에 따라 4가지 패턴이 있습니다.
아이콘이 함께 있는 패턴은 텍스트만 있는 패턴보다 인지하기 더 쉽습니다.

### States

4가지의 상태를 제공합니다.
Hover 상태는 PC Web에서만 사용됩니다.

### Title

타이틀의 제공 여부를 선택할 수 있습니다.

### Left Item

3가지 타입을 사용할 수 있습니다.

| Option Name | Description
| Avatar | 
- 아바타는 사용자를 나타내는 컴포넌트로, 이미지 또는 사용자 이름의 텍스트를 사용할 수 있습니다.
- 자세한 내용은 Avatar를 참고해주세요.

| Icon | 
- 아이콘은 변경하여 사용가능하며, 선택에 따른 액션 또한 임의로 설정할 수 있습니다.
- Icon은 LAICON 사용을 권장합니다.
- 자세한 내용은 Iconography를 참고해주세요.

| Slot | 
- Slot에는 제공되는 타입 외 이미지, 그래픽 등 필요한 요소를 자유롭게 추가할 수 있습니다.

### Right Item

상황에 따라 5가지 타입을 사용할 수 있습니다.

| Option Name | Description
| Arrow | 
- 자세히 보기 등 페이지 이동을 위한 버튼으로 사용합니다.

| Arrow + Text | 
- 자세히 보기 등 페이지 이동을 위한 버튼으로 사용합니다.
- 다음 페이지에서 설정 된 정보의 요약을 레이블로 제공합니다.

| Text | 
- 자세히 보기 등 페이지 이동을 위한 버튼으로 사용합니다.
- 다음 페이지에서 설정 된 정보의 요약을 레이블로 제공합니다.

| Icon | 
- 아이콘은 변경하여 사용가능하며, 선택에 따른 액션 또한 임의로 설정할 수 있습니다.
- Icon은 LAICON 사용을 권장합니다.
- 자세한 내용은 Iconography를 참고해주세요.

| Slot | 
- Slot은 제공되는 타입 이외의 다른 Image나 Graphic 요소 등을 활용하고자 할 때 사용합니다.

## Behavior

### Open Pulldown Menu List

Button을 선택하여 메뉴를 열 수 있습니다.

### Close Pulldown Menu List

Pulldown Menu 이외의 영역을 탭하여 닫을 수 있습니다.

### Pressed Pulldown Menu List

Pressed를 통해 페이지 이동을 할 수 있습니다.

## Usage

### Mobile

6개 이하 목록일 때의 사용을 권장합니다.
길이가 길어지는 경우, 바텀 시트 사용을 권장합니다.

## Design Specs

### Mobile

Button의 위치에 따라 컴포넌트는 상하좌우로 선택하여 사용할 수 있습니다.

스크린의 시작/끝 지점과 최소 8px의 간격을 띄워서 사용해야 합니다.
Pulldown이 설명하는 요소와 2~8px 간격을 두고 사용합니다.

### Resizing

|  | Value | Description
| 1 | Adjustable Width | 
- 텍스트 길이에 따라 값이 변하지 않습니다.
- 사용자가 임의로 너비를 조절하여 사용할 수 있습니다.
- 최소 가로 값은 112px로 그 이하로 제작되지 않게 주의합니다.
- 기본 값으로 (컴포넌트 너비 - 좌우 마진: 16) 너비를 제공합니다.

| 2 | Fixed Height | 
- 고정 값으로 컨테이너의 크기를 변경할 수 없습니다.

| 3 | Auto Height | 
- 높이 값은 텍스트 줄 수에 따라 자동으로 조절됩니다.

| 4 | Fixed Padding | 
- 고정 패딩 값으로 변경할 수 없습니다.

| 5 | Auto Height | 
- ③의 높이에 따라 변경됩니다.
- 최대 높이 값이 디바이스 세로 값을 벗어나지 않도록 주의합니다.
- 길이가 길어지는 경우, 바텀 시트 사용을 권장합니다.

## Styles

|  | Element | Properties
| 1 | Container | 
- 기본 값으로 Border가 포함되어 있습니다.
- Width: Fixed

- Minimum-width: 112px

- Height: Auto
- Background Color: Changeable

- Default: ldsg-color-white

- Border Color: Changeable

- Default: ldsg-color-gray-150

| 2 | Title | 
- Typography: Unchangeable
- Size: Unchangeable
- Color: Changeable

- Default: ldsg-gray-500

| 3 | Left Item | 
- 각 아이템의 규칙을 따릅니다.

| 4 | Right Item | 
- 각 아이템의 규칙을 따릅니다.

| 5 | Divider | 
- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-gray-150

| 6 | Text | 
- Typography: Changeable
- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black
- Disabled: ldsg-color-disabled-gray

### Child Items

| Element | Properties
| Avatar | 
- Size: Unchangeable

| Icon | 
- Iconography: Changeable
- Size: Unchangeable

- Contained: Unchangeable
- Outlined: Unchangeable

- Color: Changeable

- Default: ldsg-color-black
- Disabled: ldsg-color-disabled-gray

| Arrow | 
- Iconography: Unchangeable
- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-gray-600

| Arrow + Text | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-gray-600

- Iconography: Unchangeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-gray-600

| Text | 
- Typhography: Changeable
- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-gray-600

| Slot | 
- Size: Unchangeable

Customization

| Element | Properties
| Icon | 
- LAICON 아이콘 중 선택하여 사용할 수 있습니다.
- LINE Design System for Global Family Service (LDSG) Foundation Color 내에서 변경 가능합니다.

| Typography | 
- LDSG Typography 내에서 변경하여 사용할 수 있습니다.
- 폰트 사이즈를 변경하지 않는 것을 권장합니다.
- LDSG Foundation Color 내에서 변경 가능합니다.