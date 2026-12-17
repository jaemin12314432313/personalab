# Tab

Tab은 하위 화면 간 탐색을 위한 컴포넌트로 로컬 내비게이션에 사용됩니다. Flexible, Fixed 두 가지의 탭을 제공합니다.

## Anatomy

1. Tab Item 
1-1. Tab Item Container 
1-2. Tab Item Label 
1-3. Selected Tab Indicator 
1-4. Notification Badge 
2. Tab Container 
3. Tab Expand Button (Optional) 
4. Divider

## Element Patterns and Types

### Flexible Tab

| Margin | M (12) | S (8)
| Underline | M (2) | S (1)
| Expand Button | True | False

### Margin

탭 아이탭의 텍스트와 텍스트 간격을 조절할 수 있습니다. 괄호의 숫자는 텍스트간의 간격입니다.

### Underline

Underline의 두께를 조절할 수 있습니다. 2px의 M과 1px의 S를 제공합니다.

### Expand Button

우측의 Expand Button의 노출 여부를 선택할 수 있습니다.

### Fixed Tab

| Number of Items | 2 Items | 3 Items | 4 Items
| Side Margin | Default (16) | None (0) | 

### Number of Items

제공하는 탭 아이탬의 수를 선택할 수 있습니다. 최소 2개에서 최대 4개 까지 사용 가능합니다. 탭 아이템이 4개 이상인 경우, Flexible 탭 사용을 고려해주세요.

### Side Margin

좌,우 마진의 유무를 선택할 수 있습니다. Default로 각 16px이 적용되어 있으며 None으로 선택한 경우 화면 너비 100%로 탭을 사용할 수 있습니다.

## Behavior

### Move between Tabs
Move by Selecting a Tab Item

Swipe through The Content Area (Optional)

콘텐츠 영역을 좌, 우로 스와이프하여 탭을 이동할 수 있습니다. 옵션으로 선택할 수 있으며 기본으로 제공되지 않습니다.

### Scroll Tab Area - Flexible Tab Only

Flexible Tab에서 탭 아이템이 화면 너비를 넘어가는 경우 제공됩니다.

### Auto Scroll - Flexible Tab Only

화면 중간 (화면 너비 / 2) 뒤에 있는 탭 아이템을 선택하면, 선택된 탭 아이템이 화면 중간으로 이동하며 해당 화면의 하위 화면으로 이동합니다.
Scrollspy (Optional)
페이지를 이동하지 않고 탭에 따라 스크롤을 이동합니다. 옵션으로 제공되며 Scrollspy 사용 시 탭 간 페이지 이동은 사용할 수 없습니다. 해당 인터랙션을 사용하기 위해서는 Scrollspy 문서를 참고해주세요.

### Open Expanded Tab - Flexible Tab Only

Expand Tab List Button을 탭한 경우, Expanded Tab List가 제공됩니다. Expanded Tab List에서 Dimmed 영역을 탭하거나 Collapse Tab List을 선택하여 이전 화면으로 복귀합니다. 자세한 내용은 Expanded Tab List 문서를 참고해주세요.

## Usage

### Flexible Tab

Flexible Tab은 패딩 값을 유지하고 너비가 변경됩니다. 각 탭 아이템의 간격은 0이며, 탭 아이템 의 너비에 따라 뒤의 아이템들의 위치 값도 같이 변경됩니다. 아이템 갯수의 제한이 없습니다.

탭 아이템들의 너비가 스크린 너비보다 넓은 경우, 가로 스크롤을 옵션으로 선택할 수 있습니다. 스크린 너비보다 좁은 경우, 스크롤 되지 않습니다.

### Fixed Tab

최소 2개에서 4개의 탭 아이템을 사용할 수 있습니다. 글자의 길이가 달라 균형이 안맞는 경우 Flexible Tab 사용을 고려해주세요.

## Child Items

### Tab Items

| Option | Value |  |  | Description
| Padding | S (8) | M (12) |  | 텍스트-컨테이너 간의 패딩 값을 선택할 수 있습니다.
기본으로 S (8)을 제공합니다.
Flexible Tab에서만 제공합니다.
| Underline | S (1) | M (2) | None | 하단 바의 굵기를 선택할 수 있습니다.
기본으로 M (2)를 제공합니다.
| States | Selected | Unselected |  | 상태를 선택할 수 있습니다.
탭 중에 하나만 선택됨 (Selected)상태로 설정할 수 있습니다.
| Badge | True | False |  | 배지의 유무를 선택할 수 있습니다.

### States

| Normal | Opacity: 100%
| Hover | Opacity: 70%
| Pressed | Opacity: 50%