# Image Grid (Mobile Only)

Image Grid는 복수의 섬네일 이미지가 결합되어있습니다.
이미지 안에 부가정보와 링크가 포함되어있어 유저가 작업을 수행하는데 도움을 줍니다.

## Anatomy

1. Icon Area (Optional) 
2. Text Area (Optional 
2-1. Title (Optional) 
2-2. Sub Text (Optional) 
3. Dimmer (Optional) 
4. Border

## Element Patterns and Types

| Width | Full Width | With Margin |  |  |  |  | Full Width (375px)과 양 끝 16px의 Margin을 가진 343px에서 선택할 수 있습니다.
| Ratio | Horizontal (4:3) | Vertical (3:4) | Square (1:1) |  |  |  | 종횡비에 따라 Horizontal (4:3), Vertical (3:4), Square (1:1)로 나누어져있습니다.
| Combination | 2+(4) | 1+1 | 1+1+1 | (2)+1 | 1+(2) | (4)+2 | 섬네일 이미지의 가로・세로 개수에 따른 6개 타입에서 선택하여 사용할 수 있습니다.

### Element Patterns

### Child Elements - Image Grid Module

Icon Area와 Text Area의 유무를 선택할 수 있고, 각각의 하위 패턴이 있습니다.

| Icon Area | None | Multiple Contents | Video Player | GIF
| Text Area | True | False |  | 
Icon Area

아이콘 사이즈는 Small (28px)과 Large (34px)에서 선택할 수 있습니다.

| Size | S (28) | L (34)
Text Area

타이틀 사이즈는 Small와 Large가 있고, 서브 텍스트에 Star Rating, Icon 등과 결합하여 사용할 수 있습니다.

| Title Size | S | L |  | 
| Sub Text | Text + Star | Text・Text | Icon + Text | Icon + Text (2)

## Design Specs

### Styles

|  | Element | Properties
| 1 | Icon Area (Optional) | 
- Patterns: Changeable

- Default: Multiple Contents

- Size: Changeable

- Default: S (28)

- Color: Changeable

- Default: ldsg-color-white

- Shadow: Unchangeable

- Default: X, Y (0), Blur (0.7), Opacity (#000000, 35%)

| 2 | Text Area (Optional) | 
- 2-1. Title (Optional)
- 2-2. Sub Text (Optional)

| 2-1 | Title (Optional) | 
- Font: Changeable

- Default: ldsg-typography-en-title-s-200

- Color: Changeable

- Default: ldsg-color-white

| 2-2 | Sub Text (Optional) | 
- Patterns: Changeable

- Default: Text + Star

- Icon: Changeable

- Default

- Type: Solid (Star)
- Size: 14 x 14
- Color: ldsg-color-white

- Font: Changeable

- Default: ldsg-typography-en-text-s-100

- Color: ldsg-opacity-white-70

| 3 | Dimmer (Optional) | 
- Size: Changeable

- Default: Width 170, Height: 170

- Color: Unchangeable

- Default: Linear, #000000 (0.01%)

| 4 | Border | 
- Color: Changeable

- Default: ldsg-opacity-black-5

- Thickness: 1px