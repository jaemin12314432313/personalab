# Tab - Expanded Tab List

Expanded Tab List는 많은 탭 아이템을 한눈에 볼 수 있도록 제공하는 컴포넌트입니다. Flexible Tab과 쌍으로 사용되며 단독으로 사용할 수 없습니다.

## Anatomy

- Container
- Expanded Tab List Item
- Title
- Collapse Button

## States - Expanded Tab List Items

선택 및 미선택 두 가지 상태가 있으며 선택 상태는 중복될 수 없습니다.

## Behavior

### Open Extension Tab List

Flexible Tab의 Expand Button을 선택하여 컴포넌트를 열 수 있습니다.

### Close Extension Tab List

Collapse Button 또는 하단의 Dimmed 영역을 탭하여 닫을 수 있습니다.

### Moving Tabs

리스트 항목을 선택하면 확장 탭 리스트가 닫히며 선택된 탭에 포커스 됩니다. 포커스된 탭의 위치는 Flexible Tab 포커스 규칙에 따릅니다.

## Usage

## Sizing

### Height

|  | Element | Properties
| 1 | Tab Area | Height: Flexible
| 2 | List Area | Height: Unchangeable (Fixed)
| 3 | Dimmed Area | Minimun Height: 78
| 4 | Home Indicator (Safe Area) | 

### Width
Item Rows and Column

텍스트 길이에 따라 컨테이너 사이즈가 늘어나거나 줄어듭니다. 아이템 간 간격은 고정 값 (12)으로 컨테이너 사이즈가 늘어남에 따라 행의 너비가 늘어납니다.

|  | Element | Properties
| 1 | Padding | 
Value: Unchageable

- Left&Right Padding: 20

| 2 | Margin Between Items | 
Value: Unchageable

- Gap: 8

| 3 | Margin Between Rows | 
Value: Unchageable

- Gap: 12

Container Size and Break Rows

컨테이너의 좌-우 마진은 고정 값 (16)이며 행의 길이가 늘어날 경우 아이템 하나를 아래 행으로 내립니다.

|  | Element | Properties
| 1 | Padding | 
- Value: 16, Unchangeable

| 2 | Content Area Width | 
- Flexible
- Screen Width - Paddings