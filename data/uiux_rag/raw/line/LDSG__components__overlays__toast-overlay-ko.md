# Toast Overlay

Toast Overlay는 주로 에러, 완료 및 로딩 등 시스템 상태 안내에 사용합니다. Icon Toast, Text Toast 두 가지의 컴포넌트를 제공하며, 각 컴포넌트 별 주목도 레벨에 따라 다르게 사용해야 합니다.

## Anatomy

- Container
- Text
- Icon

## Element Patterns and Types

### Icon Toast

아이콘과 함께 제공하는 컴포넌트로 텍스트의 유무, 아이콘 타입을 선택하여 사용할 수 있습니다. Text Toast 보다 주목도가 높은 피드백에 사용합니다.

| Text | True | False |  | 
| Icon Type | Check Mark | Loading | Exclamation Mark | Custom

### Text Option

텍스트 옵션의 유무를 선택할 수 있습니다. 텍스트 사용 시 1줄을 초과하지 않습니다.

### Icon Option

아이콘 옵션을 선택할 수 있습니다. 3가지의 아이콘 옵션과 레이블을 제공하며, 필요한 경우 아이콘과 레이블을 변경하여 사용할 수 있습니다. 커스텀 옵션의 경우 원하는 아이콘을 추가할 수 있습니다.

### Text Toast

텍스트만 제공하는 컴포넌트로 화면상 위치 옵션, 줄글의 수를 선택하여 사용합니다.

| Position | Center | Bottom
| Number of Line | Single | Multiple

### Position

배치할 옵션으로 중앙 배치, 하단 배치를 선택합니다. 두 가지의 디자인이 다소 상이하기 때문에 위치 옵션 선택에 주의하여 사용합니다.

### Number of Line

줄 수에 따른 옵션으로, 한 줄 (Single Line)용 복수의 줄 (Multiple Lines)용으로 구분됩니다. 한 줄 용은 좌우 마진에 따라 컨테이너의 너비가 조절되는 반면, 복수 줄용은 컨테이너의 너비가 지정되어 있으며 줄 바꿈에 따라 높이가 변경됩니다.

## Behavior

특정 트리거에 의해 나타났다가 자동으로 사라집니다. 사용자 액션에 의해 강제로 토스트 오버레이를 종료할 수 없습니다.

### Appear and Disappear without Loading

사용자 액션 직후 나타나 4초 뒤 사라집니다.

### Appear and Disappear with Loading

Icon Toast의 경우, 옵션으로 로딩 상태를 추가할 수 있습니다. 옵션으로 로딩 상태를 추가한 경우 로딩 후 토스트에서 아이콘과 텍스트가 나타나며, N초 뒤 사라집니다. Text Toast의 경우, "Loading" 문구가 제공되고 로딩 완료 후 입력된 텍스트가 제공됩니다.

## Usage

사용자의 추가 액션이 필요 없고 간단한 정보 안내를 위해 사용합니다. 주목도에 따라 팝업, 스낵바로 대체하여 사용할 수 있는지 고려해야 합니다.

### Consider Attention Level

제공하는 피드백, 메시지의 중요도에 따라 토스트 타입을 선택합니다. 주목도가 낮을 경우 사용 흐름 방해에 영향이 적지만, 쉽게 지나칠 수 있습니다. 사용자가 놓쳐도 문제가 없는 피드백을 제공할 때 사용합니다. 주목도가 높을수록 사용 흐름에 방해가 됩니다. 더 높은 주목도가 필요한 경우 Dialog UX Guide(TBU)를 참고해 다른 다이얼로그 컴포넌트를 사용합니다.

### Prompted without User Action

### Prompted by User Action

사용자 액션에 대한 피드백으로 토스트 오버레이를 제공합니다. 토스트 오버레이가 나타나면서 화면 상 액션에 대한 피드백이 반영되어야 합니다. 예를 들어, 하트 아이콘을 선택한 경우 하트 아이콘이 Filled 아이콘으로 변경되며 토스트 오버레이가 제공됩니다.

## Design Specs

### Placement
Center

아이콘, 텍스트 토스트의 중앙 정렬 타입은 항상 화면의 중앙에 정렬됩니다.
Bottom

하단 정렬 타입은 디바이스 하단에서 16px 이상 띄워야 합니다. 하단에 Indicator가 있는 iPhone X 나, 하단 탭바가 있는 경우 요소의 상단에서 16px 이상 띄워서 사용합니다.

| Value | Description
| Bottom | 
Changeable

- Default: 16px
- Minimum: 16px

### Resizing
Icon Toast

|  | Element | Description
| 1 | Width | 고정 너비 값으로 변경할 수 없습니다.
| 2 | Height | 고정 높이 값으로 변경할 수 없습니다.
Text Toast - Center

|  | Element | Description
| 1 | Width | 너비는 텍스트 길이에 따라 패딩 값을 유지하고 조절됩니다.
| 2 | Height | 높이는 텍스트의 크기에 따라 조절됩니다.
| 3 | Padding | 고정 패딩 값으로 변경할 수 없습니다.
Text Toast - Bottom

|  | Element | Description
| 1 | Width | 
텍스트 길이에 따라 값이 변하지 않습니다.

- 사용자가 임의로 너비를 조절하여 사용할 수 있습니다.
- Default: Device width - 32

| 2 | Height | 
높이 값은 텍스트 줄 수에 따라 자동으로 조절됩니다.

| 3 | Padding | 
고정 패딩 값으로 변경할 수 없습니다.

### Styles

|  | Element | Description
| 1 | Container | 
- Size: refer to the resizing section of this document
- Background Color: Unchangeable

- Value: $ldsg-opacity-black-80

| 2 | Text | 
- Font: Unchangeable

- Value: ldsg-typography-text-m-100

- Color: Unchangeable

- Value: ldsg-color-gray-100

| 3 | Icon | 
- Custom Type: Can be replaced with icons in LAICON
- Color: Unchangeable

- Value: ldsg-color-white