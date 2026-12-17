# LIFF View

LIFF(LINE Front-end Framework)는 LINE 앱에서 구동되는 모달 뷰로 다양한 뷰 타입을 가지고 있습니다. 
패밀리 서비스에서는 Full-flex 사용을 권장하고 있으며, 상황에 따라 Sub Window 사용을 권장합니다.

## Anatomy

- Top Navigation (LUI Header)
- Native Close Button
- Sheet
- Dimmer

## Element Patterns and Types

Full-flex는 LINE 앱 바로 위 레이어에서 사용되며 패밀리 서비스에서 Sub Window는 Full-flex 레이어 위에서 사용할 수 있습니다.

### Full-flex

Full-flex View의 (2)우측 닫기 버튼은 네이티브로 웹에서 수정할 수 없습니다. 최상위 레이어에 위치합니다. 
(1) Top Navigation은 웹으로 제작되어 있으며 규칙에 따라 원하는 옵션을 선택하여 사용할 수 있습니다.

### Sub Window

Sub Window의 (2)네이티브 닫기 버튼은 닫기 아이콘 또는 "닫기" 텍스트를 사용할 수 있습니다.
우측 또는 좌측 상단에 위치할 수 있습니다. 
Top Navigation은 OS와 상관 없이 동일한 (1)Top Navigation UI를 사용합니다.
자세한 내용은 Top Navigation를 참고해주세요.

Sub Window는 높이 값을 기준으로 3가지 뷰 타입으로 구분됩니다.
뷰 타입별 높이 값은 아래와 같습니다.

|  | Compact | Tall View | Full View
| Height | 50% | 80% | 100%

## Behavior

### Open / Close Window
Full-flex

LINE App에서 서비스 버튼을 선택 한 경우 호출됩니다. 
우측 상단의 닫기 버튼을 선택하면 닫힙니다. 
Slide in/out 트랜지션만 가능하며 모션 값은 조정할 수 없습니다.
Sub Window

LINE App 또는 Full-flex에서 호출됩니다. 
우측 또는 좌측 상단의 닫기 버튼을 선택하면 닫힙니다. 
Slide in/out 트랜지션만 가능하며 모션 값은 조정할 수 없습니다.

## Usage

### Full-flex

Full Flex를 사용할 시, 우측 상단 네이티브 닫기 버튼에 주의하여 사용합니다. 
우측 상단 닫기버튼은 서비스 실행된 이후 컬러, 위치 등을 변경할 수 없고 항상 최상단 레이어에 위치합니다. 
우측 상단 닫기버튼이 항상 잘 보이도록 디자인을 해야하며, 사용자가 실수로 닫기 버튼을 누르지 않도록 유의하여 디자인합니다.
Popup on Full Flex

Full Flex에서 팝업을 띄울 경우 전체 화면에 Dimmer가 설정됩니다. 
우측 상단의 닫기 버튼은 Dimmer 레이어 위에 위치합니다. 
이 때 우측 상단의 버튼을 탭 하면 서비스 전체가 닫힙니다. 
LIFF 브라우저에서 팝업 사용 시 사용자가 실수로 닫기 버튼을 선택하지 않도록 팝업의 크기에 주의합니다.
Light / Dark Mode
Full Flex는 다크모드를 지원하며, 다크모드인 경우 닫기 버튼을 화이트로 제공합니다. 
이 경우, Top Navigation도 모드에 맞춰 사용하게 됩니다.

Solid Background

백그라운드가 화이트 또는 블랙인 경우, 모드 변경에 따라 Top Navigation의 배경 컬러도 맞춰서 변경됩니다.

Transparent Background

백그라운드가 화이트 또는 블랙인 경우, 모드 변경에 따라 Top Navigation의 배경 컬러도 맞춰서 변경됩니다.
Use with Scrollable Sheet

Transparent Background

배경 컬러를 투명으로 처리하고 사용할 수 있습니다. 
Top Navigation의 배경색을 사용하지 않는 경우, 전체 배경색을 어두운 컬러로 사용하여 요소가 잘 보이게 합니다.

Background Image

Top Navigation의 배경이 투명이고 아래 레이어에 이미지가 있는 경우, 요소의 컬러를 변경할 수 없으므로 배경 이미지 선정에 유의해야합니다. 
배너가 사용되는 경우, 이미지의 상단을 밝게 또는 어둡게 가이드하여 요소가 잘 보이도록 합니다. 
화면 전환 또는 바텀시트 스크롤 시, Top Navigation의 배경을 A)투명색에서 솔리드 컬러로 변경하거나 B) 배경 이미지를 블러 처리하여 사용할 수 있습니다.

### Sub Window

Sub Window는 Full-flex에서 모달 화면을 제공할 때 사용합니다. 
사용 시 아래 내용에 주의합니다.

- 서브 윈도우는 기존 맥락에서 벗어나 새로운 맥락에서 몰입이 필요한 경우에만 제한적으로 사용합니다.
e.g. 검색, 사진 촬영, 포스트 작성, QR 코드 스캔, 사진 편집
- 서브 윈도우에서 수행하는 과업은 단순해야하며 과업 수행 중 또는 과업 이후 즉시 기존 맥락(Main Window)으로 복귀할 수 있어야합니다.
e.g. 공유하기
Search

전체 화면을 검색창으로 사용하고자 하는 경우, Sub Window 사용을 고려합니다.
Add & Edit

추가/수정 과업을 수행하고 원래의 맥락으로 돌아오는 경우, Sub Window를 사용합니다. 
Sub Window에서는 우측 상단에 텍스트 버튼을 사용할 수 있습니다. 
또한, 닫기 버튼을 텍스트 버튼으로 제공할 수 있습니다.
Share

내용을 공유하고 다시 원래의 맥락으로 돌아오는 경우 Sub Window를 사용합니다. 
우측 상단은 텍스트 버튼으로 사용할 수 있습니다.