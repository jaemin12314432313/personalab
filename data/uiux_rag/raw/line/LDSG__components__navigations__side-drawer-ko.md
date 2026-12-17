# Side Drawer

Side Drawer는 유저들이 전체 페이지 내에서 원하는 목적지까지 접근하는 것을 제공합니다.

## Anatomy

- Header (Optional)
- Container
- Dimmer
- Divider (Optional)
- Active Area (Optional)
- Inactive Area
- Footer (Optional)

## Element Patterns and Types

| Avatar | True | False

### Avatar

Drawer는 유저의 아바타 유무에 따라 Without Avatar와 With Avatar로 나뉩니다.
메뉴 항목의 시인성을 높이기 위해 반드시 Icon + Text로 표기하며, 경우에 따라 Footer와 메뉴 항목 별 Divider는 생략할 수 있습니다.

### Child Elements
Basic List
Drawer의 메뉴는 Basic List를 사용합니다.
자세한 내용은 Basic List의 Element Patterns and Types를 참고하시길 바랍니다.

Footer
Side Drawer Footer를 사용합니다.
자세한 내용은 Footer의 Element Patterns and Types를 참고하시길 바랍니다.

## Behavior

### Opening

Drawer는 버거 메뉴 아이콘을 통해 열립니다.

### Closing

Dimmer를 탭하거나 Side Drawer를 스와이프하면 열려있던 Side Drawer는 닫히게 됩니다.

### Scrolling

Side Drawer의 항목이 많아서 첫 화면 (Above the fold)에 전부 표시되지 않는 경우, 세로로 스크롤해서 메뉴를 표시합니다.

## Usage

## Design Specs

### Styles

|  | Element | Properties
| 1 | Header (Optional) | 
- Width: Changeable (Max 80%)

- Width값을 최대 80%까지 확장할 수 있습니다.
- Default Screen Width: 280px (최대 300px)

- Height: Fixed
- Avatar

- Element Pattern: Changeable
- Size: Changeable
- Badge: Changeable
- Outline: Changeable

- Title Text

- Font: Changeable

- Default: ldsg-typography-en-title-m-200

- Sub Text

- Font: Changeable

- Default: ldsg-typography-en-text-xs-100

- Color: Changeable

- Default: ldsg-typography-en-text-xs-100

| 2 | Container | 
- Width: Changeable

- Width값을 최대 80%까지 확장할 수 있습니다.
- Default Screen Width: 280px (최대 300px)

- Height: Auto
- Color: Changeable

- Default: $ldsg-color-white

| 3 | Dimmer | 
- Width: Fixed

- Default: 240px

- Height: Fixed
- Color: Changeable

- Default: ldsg-opacity-black-40

| 4 | Divider (Optional) | 
- Width: Changeable

- Default: 280px

- Height: Fixed
- Color: Changeable

- Default: ldsg-color-gray-150

| 5 | Active Area (Optional) | 
- Icon: Changeable

- Type: Solid
- Color: Changeable

- Default: ldsg-color-black

- Font: Changeable

- Default: ldsg-typography-en-text-m-100
- Color: Changeable

- Default: ldsg-color-gray-900

- Container

- Color: Changeable

- Default: ldsg-color-gray-150

| 6 | Inactive Area | 
- Icon: Changeable

- Type: Solid
- Color: Changeable

- Default: ldsg-color-black

- Font: Changeable

- Default: ldsg-typography-en-title-m-100
- Color: Changeable

- Default: ldsg-color-gray-900

| 7 | Footer (Optional) | 
- Width: Changeable

- Width값을 최대 80%까지 확장할 수 있습니다.
- Default Screen Width: 280px (최대 300px)

- Height: Fixed
- Font: Changeable

- Default: ldsg-typography-en-title-xs-100
- Color: ldsg-color-gray-500

- Social Icon: Changeable

- Default

- Type: Ghost
- Size: Medium