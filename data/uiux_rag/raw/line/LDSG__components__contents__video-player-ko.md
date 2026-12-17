# Video Player

비디오 플레이어는 비디오를 재생하는 등 컨트롤할 때 사용합니다.

## Anatomy

- Container
- Headline (Optional)
- Center Area (Optional)
- Toolbar
- Dimmer

## Element Patterns and Types

비디오 플레이어는 두가지의 테마를 제공합니다.

| Element Pattern | Description
| Theme A | 재생/일시정지 등 기본적인 컨트롤 기능이 Center Area에 제공됩니다. 
Mobile 환경에 최적화되어 있습니다.
| Theme B | 재생/일시정지 등 기본적인 컨트롤 기능이 Toolbar에 제공됩니다. 
PC 환경에 최적화되어 있습니다.

### Scene

비디오 플레이어의 상황별 화면이 제공되며, 원하는 화면을 선택할 수 있습니다.

| Option Name | Description
| Before Playing | 영상 재생 이전의 화면입니다.
| AD | 영상 재생 이전, 광고가 보여지는 화면입니다. 광고 여부에 따라 유/무를 선택할 수 있습니다.
| Playing | 영상 재생 중인 화면입니다.
| Seek | 영상 재생 중, 특정 지점으로 이동하는 상황의 화면입니다.
| Ended | 영상 재생이 완료된 화면입니다.
| Setting | 영상 재생에 관련된 자막, 해상도, 재생 속도 등을 설정하는 화면입니다.
| Subtitle | 자막이 설정되었을 경우, 비디오 플레이어에 자막이 보여집니다.
| Error | 영상 재생이 어려운 경우 혹은 기타 에러 상황에서 보여집니다.
| Thumnail | 영상 썸네일로 재생 시간이 표기된 이미지입니다.
| Loading | 로딩이 보여지는 화면입니다.
| PIP Mode | 비디오 플레이어 영역 밖에서 다른 콘텐츠를 탐색할 때, 디바이스 모서리에서 영상을 볼 수 있습니다.

### Headline

프로필 이미지의 유/무를 선택할 수 있습니다. 
상황에 맞게 Slot을 변경하여 사용할 수 있습니다. 
Slot 옵션의 자세한 내용은 하단 Child Elements를 참고해주세요.

| Option Name | Description
| Only Title | 타이틀만 단독으로 사용할 수 있습니다.
| Title + Description | 영상에 추가 설명이 필요한 경우 사용할 수 있습니다.
| Title + Sponsor Name | 광고 영상에서만 사용할 수 있습니다.
| Title + Live | 라이브 영상에서만 사용할 수 있습니다. 
라이브에 관한 추가 옵션은 하단 Child Elements를 참고해주세요.
| Title + Description + Live | 라이브 영상에 추가 설명이 필요한 경우 사용할 수 있습니다.
| Title + Sponsor Name + Live | 라이브 영상의 광고 영상에서만 사용할 수 있습니다.
| None | 옵션을 사용하지 않습니다.

### Toolbar

상황에 맞게 Slot을 변경하여 사용할 수 있습니다.
Slot 옵션의 자세한 내용은 하단 Child Elements를 참고해주세요.

A 테마에서는 트랙에서 영상 시간(재생 중인 시간, 전체 시간)의 유/무를 선택할 수 있습니다. 
B 테마에서는 재생/일시정지 상황에 따라 이전/다음 영상 옵션을 사용할 수 있습니다.

### Control

#### Play

A 테마에서는 재생 버튼에 영상 재생 시간 유/무를 선택할 수 있습니다. 
재생/일시정지 상황에 따라 이전/다음 영상 재생 옵션을 사용할 수 있습니다.

#### Seek

영상 재생 중, 특정 지점으로 이동할 수 있습니다.

| Option Name | Description
| Video Track Move | 트랙의 Thumb을 드래그하여 시점을 변경할 수 있습니다.
| Tap To Seek | 스크린의 좌·우 영역을 더블탭하여 시점을 변경할 수 있습니다.
| Volume Value | PC에서 키보드 상·하 키를 이용하여 볼륨을 조절할 수 있습니다.

#### Ended

영상 재생이 완료된 후, 다음 영상 재생 혹은 추천 영상 리스트를 볼 수 있습니다.

| Option Name | Description
| Cancel Label (With Autoplay) | 자동 재생 설정 시, 다음 영상이 자동으로 재생됩니다.
| Replay Label | 자동 재생 미설정 시, 다시보기 버튼이 보여집니다.
| Replay Label + Outlink Label | 자동 재생 미설정 시, 다시보기 버튼과 Outlink 버튼을 통해 다른 페이지로 이동할 수 있습니다. 
버튼명은 서비스에서 설정할 수 있습니다.
| Recommended Video | 추천 영상 리스트를 통해 다른 영상으로 이동할 수 있습니다. 
추천 영상에 관한 추가 옵션은 하단 Child Elements를 참고해주세요.

#### Error

에러 상황에 따라 3가지 타입이 제공됩니다.

| Option Name | Description
| Play Error | 기타 오류로 영상을 재생할 수 없는 경우 보여집니다.
| Country Error | 해당 영상을 사용할 수 없는 국가에서 재생 시 보여집니다.
| Network Error | 네트워크 오류로 재생할 수 없는 경우 보여집니다. 
Retry 버튼을 선택하면 비디오 플레이어를 새로고침 합니다.

#### PIP Mode

디바이스 모서리에서 재생되는 영상은 Tap을 통해 재생/일시정지를 할 수 있습니다. 
기타 오류로 영상을 재생할 수 없는 경우, 에러 화면이 보여집니다.

4가지의 이미지 비율을 제공합니다. 
이미지는 가이드 라인을 벗어나지 않게 제작하는 것을 권장합니다.
상세 내용은 Usage의 Do & Don't를 참고해주세요.

### Child Elements

#### Live Option

라이브 영상에서는 라이브 태그가 기본으로 제공됩니다. 
라이브 중 혹은 라이브가 종료되는 상황에 따라 재생 시간과 뷰어 혹은 플레이어 옵션을 선택할 수 있습니다.

#### Recommended Video Option

4가지의 이미지 비율을 제공합니다. 
이미지는 가이드 라인을 벗어나지 않게 제작하는 것을 권장합니다.
상세 내용은 Usage 섹션의 Do & Don't를 참고해주세요. 
Play Icon이 포함된 썸네일을 사용할 수 있습니다.

추천 영상 리스트는 좌우 버튼 옵션이 제공됩니다. 
영상이 2개 이하일 경우, 더보기 버튼을 통해 다른 페이지로 이동할 수 있습니다. 버튼명은 서비스에서 설정할 수 있습니다.

#### Slot Option

| Option Name | Description
| Resolution | 해상도 설정 화면으로 이동할 수 있습니다. 설정한 해상도 값으로 버튼이 변경됩니다. 
사용 위치(Headline, Toolbar)에 따라 화살표 방향을 선택할 수 있습니다.
| Subtitle | 자막 설정에 따라 ON/OFF로 보여지며 기본값은 OFF입니다. 
라이브에서는 자막이 제공되지 않습니다.
| Playback Rate | 재생 속도 설정 화면으로 이동할 수 있습니다.
| Share (TBD) | 설정 화면이나 Bottom Sheet를 통해 영상을 공유할 수 있습니다.
| More | 영상 설정 화면으로 이동할 수 있습니다.
| Screen | 스크린의 설정에 따라 전체/기본 화면으로 보여집니다.
| Volume | 볼륨 설정에 따라 음소거 해제/음소거로 볼륨을 컨트롤할 수 있습니다. 
기본값은 Muted입니다. 
사운드가 없는 영상에서는 사운드 없음 아이콘이 보여집니다.
| Seek | 영상 재생 시점 15초 이전/이후로 변경할 수 있습니다. 
Skip 길이는 사용자가 입력할 수 있습니다. (기본값 15)
| Replay | 영상을 다시볼 수 있습니다.
| Outlink | 다른 페이지로 이동할 수 있습니다.
| PIP Mode | 설정에 따라 PIP Mode가 활성화되며 비디오 플레이어 영역 밖에서 영상이 보여집니다.
| See More | 광고 영상에서만 사용할 수 있습니다. 
해당 광고 페이지로 이동할 수 있습니다.
| Current Time / Duration | B 테마에서 사용할 수 있으며, 영상 시간(재생 중인 시간, 전체 시간)이 보여집니다.

## Behavior

## Usage

## Design Specs

### Resizing

비디오 플레이어의 모든 테마는 디바이스에 대응할 수 있도록 반응형으로 제작되어 있습니다. 
디바이스 너비을 기준으로 Small, Medium, Large로 조정됩니다. 
서비스에 따라 테마와 사이즈는 고정형 비디오 플레이어로도 사용할 수 있습니다.

| Width Size | Option Name | Description
| 0px ~ 1024px | Small | 모바일 디바이스에 사용할 수 있습니다.
| 1025px ~1799px | Medium | 타블렛 디바이스에 사용할 수 있습니다.
| 1800px~ | Large | PC에 사용할 수 있습니다.

타이틀은 아이콘과의 간격, 좌우 마진, 비디오 플레이어 너비를 기준으로 최대 1줄 내에서 사용할 수 있습니다.

|  | Element | Description
| 1 | Flexible Width | 가로값은 서비스에 따라 설정할 수 있습니다.
디바이스 너비를 벗어나지 않도록 주의합니다.
| 2 | Flexible Height | 세로값은 서비스에 따라 설정할 수 있습니다.
영상 비율에 맞춰 설정하는 것을 권장합니다.

### Placement

#### PIP Mode

PIP Mode 비디오 플레이어는 좌·우여백 16를 제외한 디바이스 너비 100%, 높이 70% 이내에서 설정할 수 있습니다. 
높이 70%는 홈인디케이터를 포함한 영역입니다.(iOS) 
기본 비디오 플레이어와 동일한 비율에서 커스텀할 것을 권장합니다.

#### 

#### Recommended Video Option

### Styles

#### Container

|  | Element | Properties
| 1 | Container | 
- Width: Flexible Width, 100%
- Height: Flexible Height, 100%
- Background Color: Unchangeable

- Default: ldsg-color-black

#### Headline

|  | Element | Properties
| 1 | Profile Image | 
- Follows avatar rules

| 2-1 | Title | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 2-2 | Description | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-gray-150

| 3 | Live | Tag
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

Live Time
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

Audience
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 4 | Replay | Tag
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

Live Time
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

Audience
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 5 | Sponsor Name | Tag
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-gray-150

Description
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-gray-150

| 6 | Option Slot | 
- Follows slot option items rule below

#### Toolbar

|  | Element | Properties
| 1-1 | Current Time | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 1-2 | Duration | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 2 | Video Track | 
- Follows slider rules

| 3 | Option Slot | 
- Follows slot option items rule below

| 4-1 | Previous Video Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 4-2 | Next Video Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 5 | Play/Pause Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

#### Scene

|  | Element | Properties
| 1-1 | Previous Video Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 1-2 | Next Video Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 2 | Play/Pause Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 3 | Duration | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 4-1 | AD Count | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-50

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Description Default: ldsg-color-white
- Number Default: ldsg-color-lightgreen-500

| 4-2 | Skip Button | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-50

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 5 | Play Position | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 6 | Position Gap | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 7 | Volume Value | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 8-1 | Seek | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-white-20

| 8-2 | Backward/Forward 15 sec | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 9 | Backward/Forward 15 sec | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

|  | Element | Properties
| 1 | Progress | 
- Follows progress indicator rules

| 2 | Action Button | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 3 | Replay/Out-link Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 4 | Left/Right Button | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-80

- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 5 | Recommended Videos Title | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 6 | Service See More Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 7 | Subtitle | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-40

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 8 | Error Icon | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-gray-400

| 9 | Error Description | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-gray-400

| 10 | Duration | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-50

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 11 | Loading | 
- Follows progress indicator rules

| 12 | Close Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 13 | PIP Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| 14 | Play/Pause Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

|  | Element | Properties
| 1 | Close Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-white-50

| 2 | Setting | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-50
- Pressed: ldsg-opacity-white-10

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Lable Default: ldsg-color-gray-350
- Values Default: ldsg-color-white

| 3 | Back Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-white-50

| 4 | Setting Option | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white
- Selected: ldsg-color-lightgreen-500

| 5 | Setting | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-60
- Pressed: ldsg-opacity-white-10

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Lable Default: ldsg-color-gray-350
- Values Default: ldsg-color-white

| 6 | Back Button | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-gray-350

| 7 | Lable | 
- Background: Unchangeable

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-gray-350

#### Slot Option

| Element | Properties
| Resolution | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Subtitle | 
- Iconography: Unchangeable

- Contained: Unchangeable
- Outlined: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Playback Rate | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Share | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| More | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Screen | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Volume | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Prev-15/Next+15 | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Replay | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Outlink | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| PIP Mode | 
- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| See More | 
- Background: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-opacity-black-50

- Iconography: Unchangeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white

| Current Time/Duration | 
- Typhography: Changeable

- Size: Unchangeable
- Color: Unchangeable

- Default: ldsg-color-white