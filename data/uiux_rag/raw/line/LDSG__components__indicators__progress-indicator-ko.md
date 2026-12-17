# Progress Indicator

Progress Indicator는 업로드, 다운로드 등의 진행 상황을 실시간으로 사용자에게 보여줍니다.

## Anatomy

- Track
- Indicator

## Element Patterns and Types

Linear, Circular 두 가지의 타입이 있습니다.
같이 사용하는 컴포넌트와 상황에 따라 적절한 타입을 사용합니다.

### Linear Type

선형으로 로딩 상태를 나타내며 Determinate 및 Indeterminate 타입이 있으며 각 진행 상태, 로딩 상태를 표시합니다.

| Type | Description
| Determinate | Indicator로 진행 상태를 표시하며 진행 상태에 따라 0%에서 100%으로 채워집니다.
| Indeterminate | 정해진 퍼센테이지를 나타내지 않으며 Indicator는 로딩이 완료될 때 까지 반복하여 움직입니다.
States

진행 상황에 따라 3가지의 상태를 제공합니다.

| States | Description
| Before Progress | 로딩 전 상태로 Indicator가 표시되지 않습니다.
Determinate 타입에서만 사용할 수 있습니다.
| In Progress (Default) | 로딩이 진행중인 상태입니다.
| Error | 오류로 인해 로딩이 중단된 상태입니다.

### Circular Type

원형으로 로딩 상태를 나타내며 완료 시점이 지정되지 않은 Indeterminate 타입만 제공됩니다.
Size

4가지 사이즈가 있으며 상황에 따라 선택하여 사용합니다.

| Type | Value
| Size | XS(20) | S(26) | M(40) | L(52)

## Behavior

### Linear Type

### Circular Type

## Usage

### Linear Type
File Download

- 파일 다운로드 상태를 표시할 때 사용할 수 있습니다.
팝업 등 Dimmer 위 또는 페이지 내에서 사용할 수 있습니다.
Page Loading

- 페이지를 불러오는 경우 탑 내비게이션 하단에서 사용할 수 있습니다.
- Skeleton Pattern과 함께 사용할 수 있습니다.
- Skeleton Behavior 참조

### Circular Type
Page Loading

- Skeleton을 사용할 수 없는 경우 Circular Type을 사용합니다.
Component Loading Status

- 특정 컴포넌트에 종속되어 로딩상태를 나타낼 수 있습니다.

## Design Specs

### Linear Type

|  | Element | Properties
| 1 | Track | 
- Size

- Width: Changeable

- Default: 100%

- Height: Unchangeable

- Color: Changeable

- Default: ldsg-color-gray-200

| 2 | Indicator | 
- Size

- Width: Unchangeable
- Height: Unchangeable

- Color: Changeable

- ldsg-color-brand-primary

### Circular Type

|  | Element | Properties
| 1 | Indicator | 
- Size

- XS (20)
- S(26)
- M(40)
- L(52)

- Border Width: Unchangeable

- XS (20) : 2.5px
- S(26) : 3px
- M(40) : 3px
- L(52) : 5px

- Color: Changeable

- Default: ldsg-color-white