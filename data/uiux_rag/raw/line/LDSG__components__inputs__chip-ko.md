# Chip

Chip은 다수 항목 중 한 가지 또는 여러 가지 항목을 선택할 수 있는 컴포넌트입니다.

## Anatomy

- Left Icon (Optional)
- Text Label
- Right Icon (Optional)
- Container

## Element Patterns and Types

| Element Pattern | Text Only | Side Icons | Left Icon | Right Icon
| Types | Contained | Outlined |  | 
| States | Selected | Unselected | Disabled | 
| Size | Small | Medium | Large | 

### Element Pattern

상황에 따라 사용할 수 있는 4가지 패턴을 가지고 있습니다. 아이콘이 함께 있는 패턴은 텍스트만 있는 패턴보다 인지하기 더 쉽습니다.

### Types

원하는 디자인 스타일과 상황에 따라 Contained, Outlined에서 선택할 수 있습니다. Outlined Type은 Contained Type보다 중요도가 낮습니다.

### States

Selected, Unselected, Disabled 상태를 제공합니다. Selected, Unselected 상태에서는 인터랙션에 따라 Hover, Pressed 상태를 제공합니다.

### Size

Small, Medium, Large의 3가지 사이즈를 제공합니다.

## Usage

## Design Specs

|  | Element | Properties
| 1 | Left Icon (Optional) | 
- Fill: Changeable

- Default: $ldsg-color-white

- Size: Unchangeable

| 2 | Auto Width | 
- 텍스트 길이에 따라 자동으로 넓이가 변경됩니다.

| 3 | Text Label | 
- Typhography: Changeable
- Color: Changeable

- Default: $ldsg-color-white

| 4 | Right Icon (Optional) | 
- Fill: Changeable

- Default: $ldsg-color-white

- Size: Unchangeable

| 5 | Container | 
- Fill: Changeable

- Default: $ldsg-color-brand-primary

- Border Color:

- Contained: Unchangeable
- Outlined: Changeable

- Border Width: Changeable
- Border Radius: Changeable

- Default: Phill

- Padding: Unchangeable