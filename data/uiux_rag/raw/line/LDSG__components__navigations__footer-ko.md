# Footer (Mobile Only)

Footer는 페이지의 맨 하단에 위치하며 Header에 표시할 수 없는 저작권, 사이트 내에 다른 페이지로 연결되는 링크 및 소셜 미디어 링크 등의 보충정보를 표시합니다.

## Anatomy

- Divider (Optional)
- Social Media Links (Optional)
- Items
- Copyright
- Container

## Element Patterns and Types

| Social Icon | True | False

### Social Icon

Footer는 Social Media Icon의 유무로 선택할 수 있고, 컨테이너의 높이와 컨텐츠 정렬에 따라 Side Drawer용 Footer와 Full Width용 Footer로 분류합니다.

### Child Elements
Social Icon
두 가지 Type의 Circle Solid와 Ghost가 있고 Size도 M과 L, 2가지에서 선택할 수 있습니다.
가로로 넣을 수 있는 최대 소셜 아이콘 갯수는 M사이즈로 5개, L사이즈로 6개 이고, 갯수자체에 제한은 없습니다.

| Type | Circle Solid | Ghost
| Size | M (30px) | L (36px)

## Usage

## Design Specs

### Resizing

|  | Element | Description
| 1 | Width | 
- Fixed Width: 375px
- 양 끝 최대 마진: 24px
- 너비를 변경할 수 없습니다.

| 2 | Height | 
- Auto Height
- 소셜 아이콘의 갯수와 항목의 갯수, 카피라이터의 글자수에 따라 변경됩니다.

| 3 | Social Media Links | 
- Auto Height
- 소셜 미디어 아이콘은 너비 기준으로 M사이즈는 최대 6개까지, L사이즈는 최대 5개까지 허용하고 높이로 생성하는 갯수는 제한이 없습니다.

| 4 | Items | 
- Auto Height
- 아이템은 너비 양 끝 최대 마진 24px 안에서 작성이 가능하고, 높이로 생성하는 아이템 갯수 제한은 없습니다.

| 5 | Copyright | 
- 너비 양 끝 최대 마진: 24px
- 카피라이트는 너비 양 끝 최대 마진 24px 안에서 자유롭게 작성이 가능합니다.

### Placement

Footer는 페이지와 Side Drawer의 맨 하단에 위치합니다.

### Styles

|  | Element | Properties
| 1 | Divider (Optional) | 
- Width: Changeable

- Default Screen Width: 375px

- Thickness: Changeable

- Default: 1px

- Color: Changeable

- Default: ldsg-opacity-black-5

| 2 | Social Media Links (Optional) | 
- Type: Changeable

- Default: Circle Solid

- Size: Changeable

- Default: L (36)

- Color: Changeable

- Default: ldsg-color-gray-500

| 3 | Items | 
- Font: Changeable

- Default: ldsg-typography-en-title-xs-100

- Color: Changeable

- Default: ldsg-color-gray-500

- Divider: Fixed

- Default

- Width: 11px
- Height: 1px
- Padding: 12px

| 4 | Copyright | 
- Font: Changeable

- Default: ldsg-typography-en-title-xs-100

- Color: Changeable

- Default: ldsg-color-gray-400

| 5 | Container | 
- Width: Fixed

- Default: 375px

- Height: Changeable

- Default: Max 667px

- Color: Changeable

- Default: ldsg-color-gray-150