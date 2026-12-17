# Text Area

Text Area는 2줄 이상의 글을 입력하는데 사용하는 입력 컴포넌트입니다.

## Anatomy

- Title (Optional)
- Text
- Container
- Help Text Area (Optional)
- Character Counter (Optional)

## Element Patterns and Types

| Type | Outlined | Contained |  | 
| States | Enabled | Disabled | Error | 
| Typing States | Placeholder | On Focus | On Typing | Typed
| Title | True | False |  | 
| Required | True | False |  | 
| Help Text Area | True | False |  | 

### Type

외곽선이 있는 Outlined와 컨테이너가 색으로 채워져 있는 Contained 두 가지 타입이 있습니다.

### States

Text Area는 2줄 이상의 글을 입력하는데 사용하는 입력 컴포넌트입니다.

### Typing States

| Typing States | Description | Enabled | Disabled | Error
| Placeholder | 아무것도 입력하지 않은 기본 입력 상태입니다. | O | O | O
| On Focus | 텍스트 입력 전 선택된 상태입니다. | O | X | O
| On Typing | 1글자 이상 입력중인 상태입니다. | O | X | O
| Typed | 입력 후 Text Area에서 빠져나간 상태입니다. | O | O | O

### Title

타이틀의 제공 여부를 선택할 수 있습니다.

### Help Text Area

하단의 Help Text의 유무를 선택할 수 있습니다.
Text Area Option

Help Text Area의 Character Counter Option은 총 세 가지 타입으로 Help Text Only, Help Text + Character Counter, Character Counter Only가 있습니다.

## Behavior

### Scroll

텍스트 줄 수가 지정된 영역을 벗어나면 스크롤이 생성됩니다. 줄 바꿈 시 기존에 입력된 텍스트는 위로 올라갑니다.

### Exceed Maximum Characters

지정된 텍스트 수가 넘어가는 경우, 입력은 가능하지만 Help Text에 에러메시지가 표시됩니다.

## Usage

텍스트가 2줄 이상 길어지는 경우, Text Area 사용을 권장합니다.

## Design Specs

### Resizing

|  | Element | Description
| 1 | Title Area Height | 
- Auto Height
- 타이틀 폰트 크기, 1-1 Padding에 따라 높이가 변경됩니다.

| 1-1 | Title Area Padding | 
- Adjustable Padding
- 임의로 간격을 조절할 수 있습니다.

| 2 | Help Text Area Height | 
- Adjustable Height
- 높이를 조절하여 사용할 수 있습니다.
- Min: 62
- Max: 207 (Default)

| 3 | Help Text Area | 
- Auto Height
- Help Text 폰트 크기, 3-1 Padding에 따라 높이가 조절됩니다.

| 3-1 | Help Text Padding | 
- Adjustable Padding
- 높이를 조절하여 사용할 수 있습니다.

| 4 | Margin between | 
- Fixed Margin
- 값을 변경할 수 없습니다.

| 5 | Adjustable Width | 
- 너비를 임의로 설정할 수 있습니다.
- 기본 값으로 (화면 너비 - 좌우 마진) 너비를 제공합니다.

### Styles

|  | Element | Description
| 1 | Title | 
- Font: Changeable

- Default: ldsg-typography-text-m-200

- Color: Changeable

- Default: ldsg-color-black

| 2 | Text | 
- Font: Unchangeable

- Font Family: Device Native Font
- Font Size: 16px
- Line Height: 1.4

| 3 | Container | 
- Fill: Unchageable

| 4 | Help Text | 
- Font: Changeable

- Defualt: ldsg-typography-text-s-100

- Color: Changeable

- Default: ldsg-color-gray-500

| 5 | Word Counter | 
- Font: Unchangeable

- Default: ldsg-typography-text-s-100

- Color: Changeable

- Default: ldsg-color-gray-400