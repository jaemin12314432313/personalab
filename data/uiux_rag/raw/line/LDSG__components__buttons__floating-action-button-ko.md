# Floating Action Button

최상단 레이어에 위치하는 버튼으로 주요 액션을 유도할 때 사용합니다.

## Anatomy

- Main Button Container
- Icon
- Button Label
- Child Button Container
- Child Button

## Element Patterns and Types

### Circle Floating Button

- 화면에서 가장 중요한 액션을 유도할 때 사용합니다.
- Single Action Floating Button: 한개의 액션을 수행할 수 있는 버튼으로 선택 시 연결된 액션이 실행됩니다.
- Expandable Floating Button: 복수의 액션을 수행할 수 있는 버튼으로 선택 시 Child Button으로 하위 액션을 보여줍니다.

### Pill Floating Button

- 새로고침 등 부가 액션을 유도할 때 사용합니다.
- 좌측 아이콘의 유무에 따라 패턴이 구분됩니다.
- 화면 중앙의 상단 또는 하단에 위치할 수 있습니다.
- Circle 타입의 Single Action Floating Button과 동일하게 선택 시 액션이 바로 실행됩니다.

## Behavior

### Circle Floating Button
Expandable Floating Button

- Defalut, Expanded의 두 가지 상태를 제공합니다.
- 메인 버튼을 선택하면 Expanded 상태로 변경되며 Dimmer와 함께 Child Button이 표시됩니다.
- Expanded 상태에서는 메인 버튼의 아이콘이 닫기 아이콘으로 변경됩니다.

### Pill Floating Button

- 버튼을 선택하면 액션이 바로 수행됩니다.
- Skeleton 참조

## Usage

## Design Specs

### Styles

|  | Element | Properties
| 1 | Main Button Container | 
- Fill: Changeable

- Default: ldsg-color-brand-primary

- Shadow: Changeable

- Default : ldsg-shadow-on-white-200

- Size: Unchangeable

| 2 | Main Button Icon | 
- Fill: Changeable

- Default: ldsg-color-white

- Size: Unchangeable

| 3 | Child Button Label | 
- Fill: Changeable

- Default: ldsg-color-white

- Shadow: Changeable

- Default : ldsg-shadow-on-white-200

- Size: Unchangeable

| 4 | Child Button Container | 
- Fill: Changeable

- Default: ldsg-color-white

- Shadow: Changeable

- Default : ldsg-shadow-on-white-200

- Size: Unchangeable

| 5 | Child Button Icon | 
- Fill: Changeable

- Default: ldsg-color-black

- Size: Unchangeable

|  | Element | Properties
| 1 | Container | 
- Fill: Changeable

- Default: ldsg-color-white

- Border Color: Changeable

- Default : ldsg-color-gray-300

- Border Radius: Changeable

- Default: ldsg-radius-circle

- Shadow : Changeable

- Default : ldsg-shadow-on-white-200

- Padding: Unchangeable
- Width: Auto Width
- Height: Unchangeable, Fixed Height

| 2 | Icon(Optional) | 
- Fill: Changeable

- Default

- Enabled: ldsg-color-black

- Size: Unchangeable

| 3 | Button Label | 
- Typography: Changeable

- Default: ldsg-typography-text-s-100

- Color: Changeable

- Default: ldsg-color-black