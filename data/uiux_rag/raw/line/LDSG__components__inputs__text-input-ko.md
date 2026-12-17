# Text Input

Text Input은 서비스 이용에 critical 한 정보 혹은 사용자의 정보를 입력하는데 사용하는 입력 컴포넌트입니다.

## Anatomy

- Title (Optional)
- Input Container
- Help Text Area (Optional)
- Input Area
- Prefix (Optional)
- Text
- Suffix (Optional)
- Tailing Icon (Optional)

## Element Patterns and Types

| Type | Contained | Outlined | Underlined |  | Input Container의 타입을 선택할 수 있습니다.
| States | Enabled | Disabled | Error |  | Text Input의 상태를 선택할 수 있습니다.
| Typing States | Placeholder | On Focus | On Typing | Typed | Input Area의 입력 상태를 선택할 수 있습니다.
| Title | True | False |  |  | 타이틀의 유/무를 선택할 수 있습니다.
| Required | True | False |  |  | 필수 표시의 유/무를 선택할 수 있습니다.
| Help Text Area | True | False |  |  | Help Text의 유/무를 선택할 수 있습니다.

### Type

Input Container의 타입을 선택할 수 있습니다. 서비스의 스타일과 어울리는 타입을 선택해서 사용합니다. Contained Type은 Input Container에 백그라운드가 있으며 색상을 변경할 수 있습니다. Outlined는 Input Container에 Border가 포함되어 있으며 보더의 옵션을 변경할 수 있습니다. Underlined는 밑줄이 있는 타입으로 밑줄의 속성을 변경할 수 있습니다.

### States

Enabled, Disabled 및 Error의 3가지 상태를 제공합니다.

### Typing States

인풋의 인터랙션에 따라 4가지 입력 상태를 제공합니다. Placeholder 상태는 기본 상태로 사용자가 아무런 액션을 취하지 않은 상태입니다. 텍스트 인풋을 선택하게 되면 On Focus 상태로 변경되며 Tailing Icon 영역에 Erase Icon이 제공됩니다. 텍스트를 한 글자 이상 입력 하면 On Typing 상태로 제공합니다. 텍스트를 입력하고 다른 영역을 선택하는 등 텍스트 인풋을 빠져나가는 경우 Typed 상태가 됩니다.

### Title

텍스트 인풋의 타이틀 유무를 선택할 수 있습니다. 타이틀 사용을 권장합니다.

### Required

해당 텍스트 필드의 필수, 비필수 여부를 선택할 수 있습니다. 필수 (Required)인 경우, 별표 ("*")가 타이틀 우측에 추가됩니다.

### Help Text Area

하단의 Help Text 제공 여부를 선택합니다.
Help Text Area Option

Help Text Area의 Character Counter Option은 총 세 가지 타입으로 Help Text Only, Help Text + Character Counter, Character Counter Only가 있습니다.

## Behavior

### Maximum Case

Input 창에서 텍스트를 무제한으로 입력할 수 있으나, 최대 글자수 초과 시 에러 상태로 변경 및 Help Text가 하단에 표시됩니다.

## Usage

## Design Specs

|  | Value | Description
| 1 | Fixed Height | 
- 고정 값으로 폰트 사이즈 변경 없이 컨테이너의 크기를 변경할 수 없습니다.

| 2 | Fixed Margin | 
- 고정 값으로 마진을 변경할 수 없습니다.

| 3 | Auto Height | 
- 텍스트 길이에 따라 자동으로 높이가 변경됩니다.

| 4 | Adjustable Width | 
- 너비를 임의로 설정할 수 있습니다.
- 기본 값으로 (화면 너비 - 좌우 마진) 너비를 제공합니다.

| 5 | Auto Height | 
- (3)의 높이에 따라 변경됩니다.

### Resizing Examples

|  | Case | Description
| 1 | 1개 사용 시 | 
- 한 행에서 1개의 텍스트 인풋을 사용하는 경우 화면 너비에서 좌우 마진을 제외한 너비로 사용합니다.

| 2 | 2개 사용 시 | 
- 한 행에서 2개의 인풋을 사용하는 경우 사이즈를 리사이징 하여 사용합니다.
- 사용 시 그리드에 맞춰 사용합니다. (간격 12px)

원하는 너비로 자유롭게 수정하여 사용할 수 있습니다.

## Styles

|  | Element | Properties
| 1 | Title | 
Title Text

- Typography: Changeable

- Default: ldsg-typography-text-m-200

- Color: Changeable

- Default: ldsg-color-black

Required Mark (Asterisk) - Optional

- Color: Changeable

- Default: ldsg-role-color-negative

| 2 | Input Container | 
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
| 5 | Prefix | 
Optional, none by default, Icon can be changed with Laicon icons

- Color: Changeable

- Default: ldsg-color-black

| 6 | Text | 
- Typography: Unchangeable

- Font Family: system-native
- Font Size: 16px
- Line-Height: 1.4

- Color: Changeable

- Placeholder: ldsg-color-gray-350
- On Typing/Typed: ldsg-color-black

| 7 | Suffix | 
Optional, none by default

- Color: same with placeholder color

| 8 | Tailing Icon | 
Optional, none by default, can be changed with Laicon icons

- Color: Changeable

- Default: ldsg-color-black

## Child Elements

Text input에 포함된 Input Area의 속성을 변경할 수 있습니다. State, Typing State는 해당 컴포넌트에서 변경하지 않고 Text Input의 옵션을 통해 변경합니다.

| Option Name | Options |  |  |  | Description
| States | Enabled | Disabled |  |  | Input Area에서 변경하지 않습니다.
| Typing States | Placeholder | On Focus | On Typing | Typed | Input Area에서 변경하지 않습니다.
| Prefix | True | False |  |  | 타이틀의 유/무를 선택할 수 있습니다.
| Suffix | True | False |  |  | 필수 표시의 유/무를 선택할 수 있습니다.
| Tailing Icon | True | False |  |  | Help Text의 유/무를 선택할 수 있습니다.