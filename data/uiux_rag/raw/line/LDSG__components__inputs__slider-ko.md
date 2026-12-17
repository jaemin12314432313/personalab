# Slider

Slider는 정의된 범위에서 한 개 또는 두 개의 값을 선택할 수 있습니다.

## Anatomy

- Minimum Value Icon (Optional)
- Track
- Value Label (Optional)
- Maximum Value Icon (Optional)
- Minimum Numeric Value (Optional)
- Thumb
- Fill
- Maximum Numeric Value (Optional)

## Element Patterns and Types

| Element Pattern | Basic | Side Icons | Number
| Thumb | Single | Double | 
| Value Label | True | False | 
| States | Enabled | Disabled | 
| Value | 0% | 50% | 100%

### Element Pattern

- Basic: 트랙 양 끝에 숫자나 아이콘이 없는 패턴입니다.
- Side Icons: 트랙 양 끝에 아이콘을 제공합니다.
- Numeric Value: 트랙 양 끝에 숫자를 제공하며 각 숫자는 최소값, 최대값을 나타냅니다.

### Thumb

Thumb 갯수에 따라 Single과 Double이 있습니다. Single은 하나의 값을 선택할 수 있습니다. Double은 두 개의 값의 범위를 선택할 수 있습니다.

### Value Label

Value Label의 유무를 선택할 수 있습니다.

### States

Enabled, Disabled 상태를 가집니다. Hover 또는 Pressed 시 Thumb 및 Value Label 스케일이 변경됩니다.

### Value

Value Label의 수치를 최소값, 중간값, 최대값으로 설정할 수 있습니다.

## Behavior

### Changing Values

Single Thumb는 하나의 값을 지정할 수 있고 Double Thumb는 특정 범위를 지정할 수 있습니다.

### Drag and Flick

Thumb을 PC에서는 Click and Drag 하고, Mobile에서는 Tap and Flick 하여 컨트롤합니다.

### Click Jump or Tap Jump

Track은 PC에서 Click and Jump 할 수 있고, Mobile에서는 Tap and Jump 할 수 있습니다.

## Usage

## Design Specs

|  | Value | Description
| 1 | Minimum Value Icon | 최소값을 아이콘으로 표시합니다.
| 2 | Fill | 선택된 영역을 표시합니다.
| 3 | Value Label | 텍스트 길이에 따라 자동으로 높이가 변경됩니다.
| 4 | Maximum Value Icon | 최대값을 아이콘으로 표시합니다.
| 5 | Minimum Numeric Value | 최소값을 숫자로 표시합니다.
| 6 | Thumb | 트랙을 따라 이동하며 선택한 위치의 값을 표시합니다.
| 7 | Track | 유저가 선택할 수 있는 범위가 표시됩니다.
| 8 | Minimum Numeric Value | 최대값을 숫자로 표시합니다.

### Styles

|  | Element | Properties
| 1 | Minimum Value Icon | 
- Size: Changeable

- Default: 24x24

- Color: Changeable

- Default: $ldsg-color-black

| 2 | Fill | 
- Size

- Width: Changeable
- Height: Fixed

- Color: Changeable

- Default

- Enabled: $ldsg-color-brand-primary
- Disabled: #E4E4E4

| 3 | Value Label | 
- 3-1. Value Label Container
- 3-2. Font

| 3-1 | Value Label Container | 
- Size: Fixed

- Both Width: 6px
- Both Height: 4px

- Color: Changeable

- Default

- Enabled: $ldsg-color-brand-primary
- Disabled: #E4E4E4

- Border Radius: Changeable

- Default: 5px

- Border: Optional

| 3-2 | Value Label Font | 
- Font: Changeable

- Default

- Enabled and Disabled: SF Pro Text Bold 13
- Hover: SF Pro Text Bold 20

- Color: #FFFFFF

| 4 | Maximum Value Icon | 
- Size: Changeable

- Default: 24px

- Color: Changeable

- Default: $ldsg-color-black

| 5 | Minimum Numeric Value | 
- Font: Changeable

- Default

- SF

- Color: Changeable

- Default: $ldsg-color-black

| 6 | Thumb | 
- Size: Fixed

- Enable and Disabled: 18x18
- Hover: 24x24

| 7 | Track | 
- Size

- Width: Changeable
- Height: Fixed

- Color: Changeable

- Enabled: #DFDFDF
- Disabled: #F5F5F5

| 8 | Minimum Numeric Value | 
- Font: Changeable

- Default

- Typography: SF Pro Text Regular 13
- Color: #000000

| 9 | Padding | 
- Fixed

- Enable and Disabled: 8px
- Hover: 10px