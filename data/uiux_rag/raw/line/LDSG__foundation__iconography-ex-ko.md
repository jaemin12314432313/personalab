# Iconography

LINE Design System Icon은 LAICON (LINE Atomic Icon)과 동기화 되어 있습니다. LINE Design System Icon Library를 사용하여 디자인하면, LAICON 코드를 사용하여 구현할 수 있습니다.

규칙에 맞춰 제작된 아이콘은 LINE Design System/LAICON에 등록할 수 있으며, 등록된 아이콘은 다른 서비스에서도 사용할 수 있습니다. LINE Design System Icon Library에 없는 아이콘은 LINE Design System 및 LAICON에 컨트리뷰션하여 사용합니다.

## Icon Naming Convention

3가지 카테고리가 있으며, 카테고리별 2가지의 형태가 있습니다. 카테고리, 형태, 아이콘 이름에 따라 명명됩니다.

### 1. Category

|  | Category | Description
| 1 | Pictogram | 
- UI요소로 사용되는 아이콘입니다.
- e.g. Arrow, Coupon

| 2 | Brand | 
- LINE의 브랜드 아이콘입니다.
- 외부용 서비스 사용 시 BX 검토가 필요합니다.
- e.g. LINE Music, LINE Messenger

| 3 | Private | 
- 써드파티 서비스 아이콘입니다.
- 주로 내부용 서비스에서 사용됩니다.
- e.g. Microsoft Excel, Adobe Photoshop

### 2. Shape

|  | Shape | Description
| 1 | Regular | 
- 외곽을 딴 형태의 Outlined 아이콘입니다.

| 2 | Solid | 
- 단색으로 면을 채운 형태의 Fill (Contained) 아이콘입니다.

### 3. Icon Name

- 동사보다는 명사를 이름으로 사용합니다.

- e.g. Close → Times

- 동일한 아이콘에서 다른 형태를 가진 경우, '-alt'를 추가하여 사용합니다.

- e.g. chat-alt

## Icon Design

새로운 아이콘을 디자인하여 컨트리뷰션 하는 경우 아래 디자인 가이드라인을 준수해야 합니다.

### Grid

Grid는 24x24px을 기본으로 사용합니다.

### Padding

Grid에는 상하좌우 2px의 Padding이 포함됩니다. 아이콘은 Padding을 제외한 영역 안에 그리도록 합니다.

### Key Shape

Key Shape은 각 아이콘의 기본 틀을 정의합니다. 비슷한 비율의 아이콘에 일관성을 줄 수 있습니다.

### Stroke

기본 Stroke는 1.3pt 이며 아이콘의 크기, 위치 및 목적에 따라 변경될 수 있습니다. Stroke의 Outline이 픽셀에 물리도록 제작하는 것을 권장합니다.

### Radius

Radius는 0~2px 사이에서 자유롭게 사용할 수 있습니다. 아이콘의 모티프를 보다 효과적으로 보여주고자 할 때 사용하며, 각 모서리마다 개별적으로 적용할 수도 있습니다.

### Angle

Angle은 일반적으로 45도 단위로 사용하고, 필요한 경우 15도 단위로 사용할 수 있습니다.

### Build

아이콘 제작은 다음과 같이 진행됩니다.

- 아이콘의 기능과 목적에 따라 메타포가 될 사물 혹은 개념을 정의합니다.
- 아이콘의 위치와 크기를 고려하여 Grid와 Key Shape, Angle을 지정합니다.
- 오브젝트를 넣거나 빼서 전체적인 형태를 제작합니다.
- 아이콘이 적용될 화면에 맞추어 Stroke, Radius 등 세부 사항을 조정합니다.