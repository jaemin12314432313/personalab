# Page Controller

내용이 많은 컨텐츠를 복수의 페이지로 나눠 표시합니다.
페이지 번호 또는 이전·다음 버튼을 선택하여 페이지를 변경할 수 있습니다.

## Anatomy

- Previous / Next Button
- Page Number
- Truncation

## Element Patterns and Types

| Device Size | S(Mobile) | L(Desktop) | 
| Number of Items | Default | Max | 
| Selected Item | First | Middle | Last

### Device Size

- S 사이즈는 모바일에서 사용을 권장하며 최대 7개의 페이지를 표시할 수 있습니다.
- L 사이즈는 데스크탑에서 사용을 권장하며 모바일에서는 사용할 수 없습니다.
최대 14개의 페이지를 표시할 수 있습니다.
- 두 사이즈 모두 최대 표시 페이지 수를 넘어가는 경우 두번째 또는 마지막 페이지 이전 숫자를 말줄임표(Truncation)로 대체하여 사용합니다.

## Behavior

### Interaction States
Selected Item

| Normal | 
| Hover | Background Color: Opacity 70%
| Pressed | Background Color: Opacity 50%
Unselected Item, Previous/Next Button

| Normal | 
| Hover | Background Color: Gray 150 (ldsg-color-gray-150)
| Pressed | Background Color: Gray 200 (ldsg-color-gray-200)

### Interaction
Selecting Page Number

- 이지를 선택하면, 콘텐츠 영역에서는 선택한 페이지를 보여줍니다.
- 말줄임표가 제공되는 상태에서 맨 마지막 페이지를 선택하면, 해당 페이지로 이동하고 두번째 페이지 넘버를 말줄임표로 표시합니다.
- 가운데 있는 숫자를 선택하는 경우, 두 번째 및 맨 마지막 이전 페이지 넘버를 말줄임표로 표시합니다.
Selecting Previous / Next Button

- 이전/다음 버튼을 선택하여 페이지를 변경하는 경우, 한 페이지씩 이동합니다..
- 페이지 수에 따라 말줄임표를 제공하는 방식은 Selecting Page Number와 동일합니다.

## Usage

페이지 컨트롤러는 주로 데스크탑 웹 페이지에서 사용하며 특별한 목적 없이 모바일에서 사용을 지양합니다. 
모바일에서는 페이지 컨트롤러 대신 무한 스크롤(Infinite Scroll) 사용을 권장합니다. 
모바일에서 페이지 컨트롤러를 사용하는 경우는 아래와 같습니다.

- 사업적 목적을 가지고 페이지를 분기해야하는 경우
- 사용자가 특정한 목적을 가지고 페이지를 탐색하는 경우
- 사용자가 콘텐츠의 전체 양을 가늠할 수 있어야하는 경우
- 스크롤 하단에 다른 콘텐츠가 있어 무한 스크롤을 사용하면 하단에 접근하기 어려운 경우

사업적 목적을 가지고 페이지를 분기해야하는 경우의 예시

상단 배너 또는 광고 상품의 노출을 늘리기 위한 목적으로 페이지를 분기하여 사용합니다.

## Design Specs

### Resizing

페이지 숫자가 최소로 줄어들 경우 페이지 넘버가 2개가 표시되며 가로 사이즈도 줄어듭니다. 
최대 사이즈는 모바일 데스크탑에 따라 달라집니다.
Mobile

모바일의 최대 페이지 넘버 숫자는 말줄임표를 포함하여 7개 입니다.
7개를 초과하여 컴포넌트의 너비가 늘어날 수 없습니다.
Desktop

데스크턉에서 최대 페이지 넘버 숫자는 말줄임표를 포함하여 14개 입니다.
14개를 초과하여 컴포넌트의 너비가 늘어날 수 없습니다.

### Styles

|  | Element | Properties
| 1 | Previous/Next Button | 
- Enabled

- Color: Changeable

- Default: Gray 700 (ldsg-color-gray-700)

- Disabled

- Color: Unchangeable

- Default: Disabled Gray (ldsg-color-disabled)

| 2 | Page Number | 
- Container

- Border Radius: Changeable

- Default: 5px (ldsg-radius-200)

- Background Color

- Selected: Changeable

- Default: Gray 900 (ldsg-color-gray-900)

- Unselected: Changeable

- Default: Transparent

- Hover: Changeable

- Default: ldsg-color-gray-150

- Pressed: Changeable

- Default: ldsg-color-gray-200

- Text

- Selected

- Font: Changeable

- Default: Text M Bold (ldsg-typography-text-m-200)

- Color: Changeable

- Default : White (ldsg-color-white)

- Unselected

- Font: Changeable

- Default: Text M Regular (ldsg-typography-text-m-100)

- Color: Changeable

- Default: Gray 700 (ldsg-color-gray-700)

| 3 | Truncation | 
- Same as ② Page Number > Unselected properties