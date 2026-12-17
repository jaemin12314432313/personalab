# Page Indicator

숫자 또는 점으로 전체 페이지의 양과 현재 페이지를 표시합니다.
Dot Page Indicator와 Number Page Indicator를 사용할 수 있습니다.

## Anatomy

- Activated Dot
- Inactive Dot
- Container
- Current Page
- Total Page

## Element Patterns and Types

- Dot Page Indicator, Number Page Indicator 중 하나를 선택하거나 함께 사용할 수 있습니다.
- Dot Page Indicator의 경우, 페이지 수에 따라 Dot 갯수가 달라집니다.

## Behavior

### Dot Page Indicator
Under 5 Pages

페이지 수가 5장 이하인 경우 점의 갯수는 페이지 수와 동일하게 제공됩니다.
Over 6 Pages

페이지 수가 6장 이상인 경우 점의 갯수는 축약되어 제공됩니다. 
페이지를 넘기면 점의 크기가 달라지는 인터렉션이 제공됩니다.

### Number Page Indicator

페이지 수가 6장 이상인 경우 점의 갯수는 축약되어 제공됩니다. 
페이지를 넘기면 점의 크기가 달라지는 인터렉션이 제공됩니다.

## Usage

### Dot Page Indicator

- 콘텐츠 중심의 이미지로 전체 페이지 수보다 콘텐츠 정보가 중요한 경우 사용합니다.
- 이미지 피드 등에 사용합니다.

### Number Page Indicator

- 이미지에 사용자 관여도가 높아 페이지 수를 명확하게 제공해야 하는 경우 사용합니다.
- 현재 페이지와 전체 페이지를 표시하기 때문에 Dot 타입보다 전체 콘텐츠의 양을 인지하기 쉽습니다.
- 사용자에게 자세한 이미지 정보를 필요로 하는 쇼핑몰 상품상세페이지 썸네일 등에 사용합니다.

## Design Specs

### Placement
Dot Indicator

콘텐츠의 안이나, 밖에 배치할 수 있습니다. 
이미지 밖에 배치할 때는 16px, 이미지 안에선 12px을 띄어서 사용하는 것을 권장합니다. 
필요 시 간격을 조정해서 사용할 수 있습니다.
Number Indicator

콘텐츠의 상단에 배치할 수 있습니다. 
12px를 띄워서 사용하는 것을 권장합니다. 
필요 시 간격을 조정해서 사용할 수 있습니다.

### Resizing

|  | Value | Description
| 1 | Auto Width | 
- Dot: Dot의 갯수에 따라 가로 사이즈는 자동으로 조절됩니다.
- Number: 숫자 자릿수에 따라 따라 컨테이너 너비가 자동으로 조절됩니다.

| 2 | Fixed Height | 
- 고정 값으로 컨테이너의 높이를 변경할 수 없습니다.

### Styles

|  | Element | Properties
| 1 | Dot | 
- Size

- S (Default): 5px
- L: 7px

- Color: Changeable
- Active: ldsg-gray-800
- Inactive: ldsg-gray-300

| 2 | Number Page Indicator Container | 
- Background: Changeable

- Default: ldsg-opacity-black-40

- Width: Unchageable, Auto Width
- Height: Undhageable, Auto Height
- Border: Unchangeable, ldsg-opacity-white-10

| 3 | Page Number | 
- Typhography: Changeable

- Height

- S (Default): 18px
- L: 22px

- Width: Unchageable, Auto Width
- Color: Changeable

- Default

- Active: ldsg-color-white
- Inactive: ldsg-opacity-white-50