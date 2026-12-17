# Pulldown

Pulldown을 통해 사용자는 여러 옵션을 선택할 수 있고 공간을 효율적으로 사용할수 있습니다.

## Anatomy

- Title (Optional)
- Input Container
- Help Text Area (Optional)
- Input Area

## Element Patterns and Types

| Option Name | Options | Description
| Type | Contained | Outlined | Underlined | Input Container의 타입을 선택할 수 있습니다.
| States | Enabled | Disabled | Error | Text Input의 상태를 선택할 수 있습니다.
| Title | True | False |  | 타이틀의 유/무를 선택할 수 있습니다.
| Required | True | False |  | 필수 표시의 유/무를 선택할 수 있습니다.
| Help Text Area | True | False |  | Help Text의 유/무를 선택할 수 있습니다.

### Type

Input Container의 타입을 선택할 수 있습니다. 서비스의 스타일과 어울리는 타입을 선택해서 사용합니다.
Contained Type은 인풋 컨테이너에 백그라운드가 있으며 색상을 변경할 수 있습니다.
Outlined는 인풋 컨테이너에 Border가 포함되어 있으며 보더의 옵션을 변경할 수 있습니다.
Underlined는 밑줄이 있는 타입으로 밑줄의 속성을 변경할 수 있습니다.

### States

Enabled, Disabled 및 Error의 3가지 상태를 제공합니다.

### Title

텍스트 인풋의 타이틀 유무를 선택할 수 있습니다. 타이틀 사용을 권장합니다.

### Required

해당 텍스트 필드의 필수, 비필수 여부를 선택할 수 있습니다.
필수 (Required)인 경우, 별표 ("*")가 타이틀 우측에 추가됩니다.

### Help Text Area

하단의 Help Text 제공 여부를 선택합니다.

## Usage

## Design Specs

### Placement

|  | Value | Description
| 1 | Fixed Height | 
- Fixed values
- 고정 값으로 폰트 사이즈 변경 없이 컨테이너의 크기를 변경할 수 없습니다.

| 2 | Fixed Margin | 
- Fixed values
- 고정 값으로 마진을 변경할 수 없습니다.

| 3 | Auto Height | 
- 텍스트 길이에 따라 자동으로 높이가 변경됩니다.

| 4 | Adjustable Width | 
- 너비를 임의로 설정할 수 있습니다.
- 기본 값으로 (화면 너비 - 좌우 마진) 너비를 제공합니다.

| 5 | Auto Height | 
- (3)의 높이에 따라 변경됩니다.

### Resizing

| Case 1 : One text input | Case 2 : Two text inputs
| 
- 한 행에서 1개의 텍스트 인풋을 사용하는 경우 화면 너비에서 좌우 마진을 제외한 너비로 사용합니다.
| 
- 한 행에서 2개의 인풋을 사용하는 경우 사이즈를 리사이징하여 사용합니다.
- 사용 시 그리드에 맞춰 사용합니다. (간격 12px)

원하는 너비로 자유롭게 수정하여 사용할 수 있습니다.

### Styles

|  | Element | Properties
| 1 | Title | Title Text
- Typography: Changeable

- Default: ldsg-typography-text-m-200

- Color: Changeable

- Default: ldsg-color-black

Required (*) - Optional
- Color: Changeable

- Default: ldsg-role-color-negative

| 2 | Input Container | Common
- Width: Changeable
- Height: Fixed
Contained
- Background Color: Changeable

- Default: ldsg-color-gray-150

- Border: Unchageable, None
Outlined
- Background Color: Unchageable, None
- Border Width: Changeable

- Default: ldsg-border-100

- Border Color: Changeable

- Default: ldsg-color-gray-300

Underlined
- Background Color: Unchageable, None
- Border Bottom Width: Changeable

- Default: ldsg-border-100

- Border Bottom Color: Changeable

- Default: ldsg-color-gray-300

| 3 | Help Text | 
- Typography: Changeable

- Default: ldsg-typography-text-s-100

- Color: ldsg-color-gray-500

| 4 | Input Area | 
- Icon: Unchangeable
- Color: Changeable

- Default: ldsg-color-black

| 5 | Text | 
- Typography: Unchangeable

- Font-Family: system-native
- Font-Size: 16px
- Line-Height: 1.4

- Color: Changeable

- Placeholder: ldsg-color-gray-350
- On Typing/Typed: ldsg-color-black

| 6 | Chevron Down Icon | 
- Icon: Unchangeable
- Color: Changeable

- Default: ldsg-color-black