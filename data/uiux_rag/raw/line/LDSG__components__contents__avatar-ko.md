# Avatar

Avatar는 사용자를 나타내는 컴포넌트로 이미지 또는 사용자 이름의 텍스트를 사용할 수 있습니다.

## Anatomy

- Image Container
- Text Container
- Badge
- Initial Text

## Element Patterns and Types

두 가지의 엘리먼트 패턴과 사이즈, 배지 및 아웃라인 옵션을 제공합니다.

| Element Patterns | Image | Initial Text |  |  |  |  | 
| Size | XXS | XS | S | M | L | XL | XXL
| Badge | None | Number | Icon | Dot |  |  | 
| Outline | True | False |  |  |  |  | 

### Element Pattern

이미지를 포함할 수 있는 이미지 타입과 사용자의 이니셜 텍스트를 제공하는 타입 두 가지를 사용할 수 있습니다. 이미지 타입은 Default 이미지가 포함되어 있습니다. 이니셜 타입의 텍스트 및 컨테이너 색상을 변경할 수 있습니다.

Avatar 이미지가 없는 경우, Default 이미지를 랜덤으로 제공합니다.

### Size

일곱 가지의 사이즈 베리에이션을 제공합니다. 제공되는 사이즈를 사용하는 것을 권장합니다.

| Size Option | XXS | XS | S | M | L | XL | XXL
| In Pixel | 24 | 32 | 42 | 50 | 60 | 72 | 118

### Badge Option

네 가지의 배지 옵션을 사용할 수 있습니다. XS, S 사이즈에서는 None 옵션만 제공합니다.

| Option | Description
| None | 배지 등 다른 요소가 없는 상태입니다.
| Number | 알림의 개수를 나타냅니다. Notification Badge를 사용합니다.
| Icon Button | 배지 형태의 아이콘 버튼입니다. 아이콘을 변경할 수 있으며 해당 선택 시 액션을 지정할 수 있습니다.
| Dot | 알림의 유무를 나타냅니다. Notification Badge를 사용합니다.

## Behavior

### Interaction States

선택 가능 (Clickable, Touchable) 여부를 옵션으로 사용할 수 있으며, 선택이 가능한 상태에서는 Hover, Pressed 상태가 제공됩니다.

| Hover | Opacity: 70%
| Pressed | Opacity: 50%