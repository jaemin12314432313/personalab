# Segmented Control

2개이상의 비슷한 레벨의 기능을 가진 버튼을 한군데에 모아 컨트롤 할 수 있습니다.

## Anatomy

- Segmented Container
- Label
- Segmented Control Container

## Element Patterns and Types

| Type | Padded | Contained | ＆nbsp;
| Size | S(32) | M(36) | L(44)
| Number of Items | 4 items | 3 items | 2 items

### Type

서비스의 디자인 스타일에 맞춰 두가지 타입에서 선택하여 사용하실수 있습니다.

### Size

### Number of items

제공하는 세그먼트 item의 수를 선택할 수 있습니다.
최소 2개에서 최대 4개 까지 사용 가능합니다.

## Behavior

### Selecting and Switching Segments

## Usage

## Design Specs

### Style

|  | Element | Properties
| 1 | Segmented Container | Contained Type
- Selected

- Background Color: Changeable

- Default : ldsg-color-black

- Unselected

- Background Color: Transparent

Padded Type
- Selected

- Background Color: Changeable

- Default : ldsg-color-white

- Border: Unchageable, None

- Default: ldsg-color-gray-250

- Unselected

- Background Color: Transparent

| 2 | Label | Contained Type
- Selected

- Font: Changeable

- Default: ldsg-typogrpahy-text-S-200

- Color: Changeable

- Default: ldsg-color-white

- Unselected

- Font: Changeable

- Default: ldsg-typogrpahy-text-S-200

- Color: Changeable

- Default: ldsg-color-black

- Padded Type
Padded Type
- Selected

- Font: Changeable

- Default: ldsg-typogrpahy-text-S-200

- Color: Changeable

- Default: ldsg-color-Black

- Unselected

- Font: Changeable

- Default: ldsg-typogrpahy-text-S-200

- Color: Changeable

- Default: ldsg-color-gray-400

| 3 | Segmented Control Container | Contained Type
- Border Color:Unchangeable

- Default: ldsg-color-gray-250

Padded Type
- Background Color: Unchangeable

- Default : ldsg-color-gray-200

### Resizing

|  | Element | Description
| 1 | Adjustable Width | 
- 컨테이너의 너비에 따라 변경되는 너비 값입니다.
- 임의로 수정할 수 없습니다.

| 2 | Fixed Height | 
- 사이즈 별로 지정되어 있으며, 변경할 수 없습니다.

| 3 | Adjustable Width | 
- 고정 패딩 값으로 변경할 수 없습니다.

예제 1. 컨테이너의 측면 너비를 조정