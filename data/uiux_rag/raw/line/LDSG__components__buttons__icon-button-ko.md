# Icon Button

아이콘과 레이블로 구성된 버튼으로 주로 다른 컴포넌트에 종속되어 사용됩니다.

## Anatomy

- Container
- Icon
- Text

## Element Patterns and Types

| Type | Contained | Outlined | Slot
| States | Enabled | Disabled | 
| Size | S (32) | L (52) | 

### Type

원하는 디자인 스타일과 상황에 따라 Contained, Outlined, Slot에서 선택할 수 있습니다. 
Slot 영역에서는 아이콘외 다른 이미지나 그래픽 요소를 사용할 수 있습니다. 
Icon은 LAICON 사용을 권장합니다.
자세한 내용은 Icongraphy를 참고해주세요.

### States

4가지 상태가 있으며 컴포넌트 라이브러리에서는 Enabled, Disabled 두 가지 상태를 제공합니다. 
Disabled 상태는 ldsg-color-disabled-gray(#E4E4E4)를 사용합니다.

### Size

2개의 사이즈가 있으며, 제공되는 사이즈를 사용하는 것을 권장합니다. 
아이콘이 사용자가 이해하기에 충분히 직관적인 메타포일 경우 레이블 없이 아이콘을 단독으로 사용할 수 있습니다.

### Badge Option

Badge 옵션을 사용할 수 있습니다.
자세한 내용은 Badge를 참고해주세요.

| Option Name | Description
| None | 
- 기본 값(Default)으로 뱃지 옵션이 사용되지 않는 경우입니다.

| Dot Badge | 
- 기존 메뉴 또는 서비스에 업데이트 소식이 있는 경우 사용합니다.

| Number Badge | 
- 새로운 소식을 카운트 할 수 있는 기능에 사용합니다.
- 원형 뱃지 내부에 숫자를 표시하며 1부터 999까지 표시할 수 있고 초과 시 '999+' 로 표기합니다.
- 숫자 길이에 따라 뱃지 컨테이너의 너비 형태가 자동으로 변형됩니다.

## Icon Button Group

복수의 아이콘 버튼이 필요한 경우 아이콘 버튼 그룹을 사용할 수 있습니다.

### Size

아이콘 버튼의 사이즈에 따라 2개의 사이즈가 있으며, 제공되는 사이즈를 사용하는 것을 권장합니다.

### Number of Items

버튼 아이템의 수를 선택할 수 있습니다. 최소 3개에서 최대 5개 까지 사용 가능합니다. 
버튼 아이템이 5개 이상인 경우, Expanded 사용을 고려해주세요.

## Usage

버튼 간 동일한 여백을 두고 배치합니다.

## Design Specs

### Styles

|  | Element | Properties
| 1 | Container | 
- 텍스트 길이 (3)에 따라 자동으로 넓이가 변경됩니다.
- Color: Changeable

- Hover: Opacity: 70%
- Pressed: Opacity: 50%

| 2 | Icon | 
- Iconography: Changeable

- Contained: Unchangeable
- Outlined: Unchangeable

- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black
- Disabled: ldsg-color-disabled-gray

| 3 | Text | 
- Typhography: Changeable
- Size: Unchangeable
- Color: Changeable

- Default: ldsg-color-black
- Disabled: ldsg-color-disabled-gray

## Customization

| Icon | 
- LAICON 아이콘 중 선택하여 사용할 수 있습니다.
- LINE Design System for Global Family Service (LDSG) Foundation Color 내에서 변경 가능합니다.

| Typography | 
- LDSG Typography 내에서 변경하여 사용할 수 있습니다.
- 폰트 사이즈를 변경하지 않는 것을 권장합니다.
- LDSG Foundation Color 내에서 변경 가능합니다.