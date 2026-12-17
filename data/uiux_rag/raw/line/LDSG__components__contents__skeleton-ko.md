# Skeleton

콘텐츠를 불러오는 동안 가상의 위치를 표시하여 체감 로딩 시간을 줄여줍니다.

## Anatomy

- Skeleton Item

## Behavior

좌측 상단에서 우측 하단 방향으로의 그라디언트 애니메이션을 사용합니다. 
*LIFF 환경에서 우측 상단의 닫기 버튼은 네이티브 요소로 Skeleton으로 표시할 수 없습니다.

## Usage

서비스 진입, 페이지 전환 등의 콘텐츠를 불러오는 다양한 환경에서 사용할 수 있습니다. 
Skeleton을 사용하기 어려운 경우, Progress Indicator 사용을 고려합니다.

### Entry Service

서비스 진입 시 페이지의 대략적인 레이아웃을 Skeleton으로 표시합니다.

### Page Transition

페이지 전환 시 Skeleton으로 표시할 수 있습니다.

## Design Specs

|  | Element | Properties
| 1 | Width | 
- 자유롭게 변경하여 사용할 수 있습니다.

| 2 | Height | 
- 자유롭게 변경하여 사용할 수 있습니다.

| 3 | Background Color | 
- Unchangeable

- ldsg-color-gray-150