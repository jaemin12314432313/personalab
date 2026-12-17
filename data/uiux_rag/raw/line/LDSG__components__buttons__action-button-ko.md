# Action Button

Action Button은 사용자 액션을 확인하거나 실행합니다. Fixed, Flexible 및 Full-Bleed의 3가지 버튼을 제공합니다.

## Anatomy

- Icon (Optional)
- Text Label
- Container

## Element Patterns and Types

| Flexible | Fixed | Flexible |  |  | 
| Element Pattern | Icon + Text | Text Only | Icon Only |  | 
| Type | Contained | Outlined | Ghost |  | 
| States | Enabled | Disabled |  |  | 
| Size | XL | L | M | S | XS

### Flexible

- Fixed Button은 좌우 양쪽에 고정된 패딩 값이 없어 너비를 자유롭게 조절할 수 있습니다.
- Flexible Button은 좌우 양쪽에 동일하게 고정된 패딩 값을 가지고 있어 글자 수에 따라 너비가 조정됩니다. 사용 시 너비를 조절하지 않습니다.

### Element Pattern

아이콘의 유무에 따라 Icon + Text, Text Only, Icon Only 3가지 패턴을 제공합니다. Icon + Text은 다른 패턴들보다 인지하기 쉽습니다.

### Type

Container의 속성에 따라 Contained, Outlined, Ghost 타입을 제공합니다. Ghost Button은 Container가 없지만 Fixed Button이나 Flexible Button처럼 영역은 존재합니다.

### States

기본으로 4가지의 상태를 제공합니다. Hover 상태는 PC Web에서만 사용됩니다. Disabled 상태는 Enabled의 상태의 색상과 관계없이 Disabled 컬러 ($ldsg-color-disabled-gray, #E4E4E4)를 사용합니다.

### Full-Bleed Button

Full-Bleed Button 너비를 100%로 사용하는 버튼입니다. Radius가 없는 Contained 버튼을 사용합니다. 홈 인디케이터가 있는 디바이스 (375 x 812 이상 사이즈)를 디자인하는 경우 해당 옵션을 사용합니다.

| Option Name | Options | Description
| iPhone Home Button | True | False | 아이폰 X 이상의 크기 iOS 디바이스를 디자인할 때 사용합니다.
| Icon | True | False | 아이콘의 유무를 선택할 수 있습니다.

## Usage

### Full-Bleed Button

Full-Bleed 버튼을 사용하는 경우, 스크롤되지 않고 하단에 붙여서 사용합니다. 또한, Home Indicator의 색상은 버튼의 색상과 동일한 색상을 사용합니다.

## Customization

| Background Color | 
- LINE Design System for Global Family Service (LDSG) Foundation Color 내에서 변경 가능합니다.

| Radius | 
- 3, 5, 7 중 선택하여 사용할 수 있습니다.

| Typography | 
- LDSG Typography 내에서 변경하여 사용할 수 있습니다.
- 폰트 사이즈를 변경하지 않는 것을 권장합니다.
- LDSG Foundation Color 내에서 변경 가능합니다.

| Icon | 
- LAICON 아이콘 중 선택하여 사용할 수 있습니다.
- LDSG Foundation Color 내에서 변경 가능합니다.