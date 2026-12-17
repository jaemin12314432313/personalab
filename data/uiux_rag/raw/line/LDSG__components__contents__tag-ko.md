# Tag

Tag는 리스트, 이미지 등의 컴포넌트에서 부가정보를 표시하기 위해 사용합니다.

## Anatomy

- Icon (Optional)
- Container
- Text

## Element Patterns and Types

좌측 아이콘 유무에 따른 2개의 Element Pattern과 Type, Radius 및 Ratio를 옵션으로 제공합니다.

| Element Pattern | Text + Icon | Text Only | 
| Type | Contained | Outlined | Ghost
| Radius | Rectangle | Pill | 
| Ratio | Rectangle | Square (1:1) | 

### Element Pattern

좌측 아이콘의 유무에 따라 두 가지 패턴으로 분류됩니다.

### Type

컨테이너의 백그라운드, 보더 속성에 따라 세 가지 타입으로 분류됩니다.

### Radius

Radius에 따라 두 가지로 분류됩니다. Rectangle 타입은 직사각형 타입으로 LINE Design System for Global Family Service (LDSG) Foundation 범위에서 Radius 값을 변경할 수 있습니다. Pill Type은 Radius가 50%이며 Radius를 변경할 수 없습니다.

### Ratio

비율에 따라 2가지로 분류됩니다. Square 타입은 정사각형으로 한 글자만 입력할 경우 사용합니다.

## Usage

## Resizing

Flexible 컴포넌트로 좌우 패딩 값을 유지하며 텍스트 길이에 따라 가로 너비가 변경됩니다.

| 1 | Padding | Unchangeable
| 2 | Width | Flexible Width
| 3 | Height | Fixed Height

### Resizing Examples