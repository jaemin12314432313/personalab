# Top Navigation

탑 내비게이션은 화면 상단에 위치하여 내비게이션 기능을 제공하는 컴포넌트입니다. 
본 문서에서는 LIFF(LINE Front-end Framework) 브라우저의 Full-flex, Sub Window 탑 내비게이션을 다룹니다. 
패밀리 서비스에서 사용을 권장하는 LIFF 브라우저 뷰 타입 문서를 확인하고 본 문서를 보시는 것을 권장합니다.

## Anatomy

- Container
- Left Icon Area
- Title Area
- Right Icon Area

## Element Patterns and Types

LIFF Brower 탑 내비게이션을 뷰 타입과 OS별로 제공합니다.
종류에 따라 옵션 및 사용 방법에 차이가 있습니다.

|  | OS 구분 | 높이 | 닫기 버튼 위치 | 닫기 버튼 제공 방법
| Full-flex | O | 
- iOS : 44
- Android : 56
| 우측 고정 | 아이콘만 가능
| Sub Window | X | 50 | 우측/좌측 중 선택 | 아이콘 또는 텍스트로 제공

Full-flex, Sub Window에 관한 내용은 LIFF를 참고해주세요.

### Full-flex Top Navigation

Full-flex 뷰는 패밀리 서비스에서 메인 윈도우로 사용을 권장하는 LIFF 뷰 타입입니다.
Full-flex 탑 내비게이션은 iOS, Android 두 가지 OS에 맞춘 디자인을 제공합니다.

| Left Items | Title Area | Right Items
| 1 Icon | Title Text | Close + 1 Icon
| 2 Icons (iOS Only) | Logo | Close + 2 Icons (Android Only)
| Text Button (iOS Only) | None | Close Icon Only
| None |  | 

- Left Icons: 2 Depth 이상의 화면에서 첫 번째 아이콘은 뒤로가기 버튼을 사용합니다. 그 외의 아이콘은 LUI Icon 범위에서 변경이 가능합니다.
- Title Area: 타이틀 영역은 기본으로 텍스트로 제공하지만, 로고 이미지를 넣거나 타이틀 영역을 삭제할 수 있습니다.
- Right Icons: 우측 아이콘 영역에서 닫기 아이콘 버튼은 항상 제공됩니다. 
닫기 아이콘 외의 다른 아이콘은 LUI Icon 범위에서 변경이 가능합니다.
Full-flex - Title Area

타이틀 영역에서는 3가지의 옵션을 사용할 수 있습니다.
텍스트, 로고, 미제공 옵션이 있습니다.
로고의 경우 원하는 이미지를 포함할 수 있습니다.

### Sub Window Top Navigation

서브 윈도우 헤더는 OS의 구분 없이 제공됩니다. 
닫기 버튼은 좌측 또는 우측에 배치될 수 있으며, 텍스트 또는 아이콘 중 선택할 수 있습니다. 
닫기 버튼의 위치를 기준으로 크게 세 가지 패턴으로 분류됩니다. 
타이틀 영역은 모든 패턴에서 동일한 옵션을 가집니다.
Sub Window - Title Area

타이틀 영역에서는 3가지 옵션을 사용할 수 있습니다. 
텍스트, 로고, 미제공 옵션을 선택할 수 있습니다. 
로고의 경우 원하는 이미지 파일을 추가하여 사용할 수 있습니다.
Sub Window - Right Close Button

우측 상단에 네이티브 닫기 버튼이 위치한 서브윈도우 탑내비게이션 패턴입니다. 
아래 옵션을 사용할 수 있습니다.

| Left Items | Title Area | Right Items
| 1 Icon | Title Text | Close + 1 Icon
| 2 Icons | Title Text + Sub Text | Close Icon Only
| Text Button | Logo | Close Text Only
|  | None | 
Sub Window - Left Close Button

좌측 상단에 네이티브 닫기 버튼이 위치한 서브윈도우 탑내비게이션 패턴입니다. 
아래 옵션을 사용할 수 있습니다.

| Left Items | Title Area | Right Items
| Close + 1 Icon | Title Text | 1 Icon
| Close Icon Only | Title Text + Sub Text | Close Text Only
| Close Text Only | Close Icon Only | Text Button
|  | Close Text Only | 
Sub Window - Left Title

우측 상단에 네이티브 닫기 버튼이 위치하고 좌측 영역에 타이틀을 제공하는 서브윈도우 탑내비게이션 패턴입니다. 
아래 옵션을 사용할 수 있습니다.

| Left Items | Title Area | Right Items
| 1 Icon | Title Text | Close + 1 Icon
| None | Title Text + Sub Text | Close + 2 Icons
|  | Logo | Close Icon Only
|  | None | Close Text Only

## Design Specs

### Container

| Element | Properties
| Background Color | 
- Changeable

- Default

- Light Mode: ldsg-color-white (#ffffff)
- Dark Mode: ldsg-color-gray-900 (#111111)

| Width | 
- Flexible Width

| Height | 
- Unchangeable

- Full-flex iOS: 44
- Full-flex Android: 56
- Sub Window: 50

### Margins & Gaps

탑 내비게이션 안의 간격은 고정 값으로 변경할 수 없습니다. 
컴포넌트의 패턴과 유형에 따라 다른 값을 가지고 있습니다.
Full-flex

Sub Window

### Title Area

타이틀 영역은 간격을 두고 컨테이너 너비에 따라 변경됩니다. 
최소 사이즈(320, iPhone SE)를 고려하여 136px 이내로 텍스트가 들어올 수 있도록 주의해야합니다. 
영역보다 텍스트가 길어질 경우 자동으로 말줄임표 처리가 됩니다.

- Width: 136 px
- Height: 24 px

|  | Element | Properties
| 1 | Title Text | 
- Token: ldsg-typography-title-m-200(EN/TH 17px, JP/TC 16px), Unchangeable
- Color: Changeable

- Default

- Light Mode: ldsg-color-gray-900 (#111111)
- Dark Mode: ldsg-color-white (#000000

### Button Area
Icons

Top Navigation의 아이콘은 LUI 아이콘으로 지정된 아이콘 사용을 권장합니다. 
LUI 아이콘 외 다른 아이콘을 사용하는 경우, LUI 아이콘들과 스타일을 맞춰서 사용합니다. 
LUI 아이콘 굵기는 1.5 입니다. 
라이브러리에서 제공하는 아이콘은 LAICON을 통해 개발에서 바로 사용할 수 있습니다.

LUI Icons on LAICON >
Figma Library >

| Element | Properties
| Close Icon | 
- Color: Unchangeable

- Light Mode: ldsg-color-black (#000000)
- Dark Mode: ldsg-color-white (#ffffff)

- Width: 1.5, Unchangeable
- Size: Unchangeable

- Height: 24px
- Width: 24px

| Other Icons | 
- Color: Changeable

- Default

- Light Mode: ldsg-color-black (#000000)
- Dark Mode: ldsg-color-white (#ffffff)

- Width: 1.5, Unchangeable
- Size: Unchangeable

- Height: 24px
- Width: 24px

Text Buttons

텍스트 버튼 컨테이너의 너비는 최소 40px, 최대 75px로 고정되어 있으며 텍스트는 고정된 너비를 넘길 수 없습니다.

| Element | Properties
| Container | 
- Min-width: 40
- Max-width: 75

| Typography | 
- ldsg-typography-text-m-200, Changeable

| Color | 
- Changeable

- Default

- Light Mode: ldsg-color-gray-900 (#111111)
- Dark Mode: ldsg-color-white (#000000)

### Customization

커스터마이징 시 네이티브 닫기 버튼을 주의합니다. 
닫기 버튼을 제외한 LIFF Top Navigation의 요소는 웹으로 구현되어 있습니다. 
가이드를 벗어나지 않게 사용하는 것을 권장하지만, 꼭 필요한 경우 닫기 버튼을 제외한 다른 부분을 변경하여 사용할 수 있습니다. 
Full Flex의 닫기 버튼은 Black(ldsg-color-black, #000000) 또는 White(ldsg-color-white, #FFFFFF) 중 선택하여 사용할 수 있으며, 서비스가 처음 호출 될 때 설정된 컬러는 서비스 가 종료될 때까지 변경할 수 없습니다.
Background Color

백그라운드 컬러를 조정할 수 있습니다. 
투명도 조정하거나 다른 솔리드 컬러를 사용할 수 있습니다.
Using Different Icons and Text Colors when Switching to Sub-windows

최초 서비스 호출 시 White 타입을 사용한 이후 다른 화면에서 Black 타입으로 바꾸는 것은 불가능합니다.
Changeable Icon, Text Color & Position between Main and Sub Window

메인 윈도우에서 서브 윈도우를 호출할 때 닫기 버튼을 포함한 아이콘과 텍스트를 다른 컬러로 변경하거나 닫기 버튼의 위치를 변경할 수 있습니다.