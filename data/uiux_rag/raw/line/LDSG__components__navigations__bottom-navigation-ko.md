# Bottom Navigation

화면 하단에 위치하며 주요 화면으로 이동할 수 있는 버튼을 제공합니다.

## Anatomy

- Container
- Icon Button
- Icon
- Text (Optional)

## Element Patterns and Types

| Element Pattern | Icon + Text | Icon Only | Slot + Text | Slot
| Number of Items | 3 Column | 4 Column | 5 Column | 
| States | Selected | Enabled | Disabled | 
| iPhone Home Button | True | False |  | 

### Element Pattern

- 아이콘의 유무에 따라 Icon + Text, Icon Only, Slot + Text, Slot Only 4가지 패턴을 제공합니다.
Icon + Text 사용을 권장합니다.
- Icon Only의 경우, 직관적으로 충분히 이해할 수 있는 아이콘인 경우에만 사용합니다.
- Slot에는 지정된 패턴 외에 다른 이미지나 그래픽 등 요소를 추가할 수 있습니다.

### Number of Items

- 3가지 컬럼을 제공하며, 제공되는 타입 외에 임의로 변경하지 않는 것을 권장합니다.

### States

- Selected, Enabled, Disabled의 3가지 상태를 가집니다.
- 아이콘은 Selected 상태 일 때 Solid, Enabled 상태일 때 Regular 사용을 권장합니다.
- Disabled 상태는 Enabled의 상태의 색상과 관계없이 Disabled 컬러 (ldsg-color-disabled-gray, #E4E4E4)를 사용합니다.

### Home Indicator

홈 인디케이터 유/무를 선택할 수 있습니다.
홈 인디케이터가 있는 디바이스 (375 x 812 이상 사이즈)를 디자인하는 경우 해당 옵션을 사용합니다.

### Badge Option

Badge 옵션을 통해 업데이트 상태를 노출할 수 있습니다.
자세한 내용은 Badge 문서를 참고해주세요.

| Option Name | Description
| None | 기본 값 (Default)으로 제공됩니다.
| Dot Badge | 기존 메뉴 또는 서비스에 업데이트 소식이 있는 경우 사용합니다.
| Number Badge | 새로운 소식을 카운트 할 수 있는 기능에 사용합니다. 
원형 뱃지 내부에 숫자를 표시하며 1부터 999까지 표시할 수 있고 초과 시 '999+' 로 표기합니다. 
숫자 길이에 따라 뱃지 컨테이너의 너비 형태가 자동으로 변형됩니다.

## Behavior

앱 화면의 최하단에 고정되어 스크롤 시에도 사라지지 않습니다.

## Usage

## Design Specs

### Resizing

|  | Value | Description
| 1 | Auto Width | 가로 값은 스크린 너비에 따라서 조정됩니다. (스크린 너비의 100%)
| 2 | Auto Height | 아이콘 및 텍스트 옵션에 따라 변경되는 높이값으로 임의로 변경할 수 없습니다.

### Spacing

버튼 간 동일한 여백을 두고 배치합니다. 각 아이콘에 대한 자세한 내용은 Icon Button 문서의 Usage를 참고해주세요.

### Styles

|  | Element | Properties
| 1 | Container | 
- Width: Flexible Width, 100%
- Height: Auto
- Background Color: Changeable

- Default: ldsg-color-white

| 2 | Icon | 
- Iconography: Changeable

- Contained: Unchangeable
- Outlined: Unchangeable

- Size: Unchangeable
- Color: Changeable

- Default (Selected): ldsg-color-black
- Enabled: ldsg-gray-600
- Disabled: ldsg-color-disabled-gray

| 3 | Text | 
- Typography: Changeable

- Size: Unchangeable
- Color: Changeable

- Default (Selected): ldsg-color-black
- Enabled: ldsg-gray-600
- Disabled: ldsg-color-disabled-gray