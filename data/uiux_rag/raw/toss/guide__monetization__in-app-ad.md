# 인앱 광고

인앱 광고는 유료 결제 없이도 앱에서 수익을 만드는 가장 빠른 방법이에요. 앱인토스에 광고를 등록하면 별도의 결제 기능 없이도 앱 출시 첫날부터 수익을 만들 수 있어요. 이 문서에서는 광고 수익이 어떻게 만들어지는지, 어떤 광고를 어디에 배치하면 좋은지를 쉽게 설명해요.

### 인앱 광고란 <a href="#what-is-in-app-ad" id="what-is-in-app-ad"></a>

인앱 광고는 앱 화면 안에서 사용자에게 노출되는 광고예요. 서비스 흐름을 방해하지 않으면서 자연스럽게 보여주고, 그 노출로 수익을 만들어요.

광고 수익은 두 가지로 정해져요.

* 얼마나 많이 보여줬는지 **(노출 수)**
* 한 번 보여줄 때 얼마를 버는지 **(eCPM)**

<details>

<summary>노출 수</summary>

광고가 사용자 화면에 실제로 나타난 횟수예요. 많을수록 수익 기회가 늘지만, 너무 많으면 사용자 경험이 나빠질 수 있어요.

</details>

<details>

<summary>eCPM</summary>

광고 1,000회 노출당 수익이에요. 높을수록 수익이 크고, 광고 유형과 사용자 집중도에 영향을 받아요. 사용자가 집중해서 볼수록 광고 효과가 커져 단가가 올라가고, 집중도가 낮으면 단가가 내려가요.

</details>

이 둘을 곱하면 예상 수익이 나와요.

`예상 수익 = 노출 수 × eCPM ÷ 1,000`

예를 들어 오늘 광고가 100,000번 노출됐고 eCPM이 5,000원이면, 100,000 × 5,000 ÷ 1,000 = 500,000원이에요.

***

### 인앱 광고 유형 <a href="#in-app-ad-types" id="in-app-ad-types"></a>

아래 세 가지 광고를 함께 쓸 때 가장 효과적이에요. 하나만 쓰는 것보다 조합해서 쓰면 전체 수익이 크게 늘어나요.

#### 전면형 광고 <a href="#interstitial-ad" id="interstitial-ad"></a>

화면 전환 시점에 전체 화면으로 나타나는 광고예요.

* 특징: 강제 노출(사용자가 반드시 보게 돼요)
* 추천 위치: 화면 이동 직전·직후 (예: 결과 화면에서 다음 단계로)
* 노출 수: 중간
* eCPM: 중간
* 적합한 상황: 단계가 끊기는 지점(레벨 완료, 예약 완료 등), 사용자가 자연스럽게 멈추는 순간

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FrvqNa6qQbO5Mx2aRdeiB%2Fimage.png?alt=media&amp;token=7380f6f5-3f65-4c97-b7b9-bb4cf866fcbf" alt=""><figcaption></figcaption></figure>

#### 리워드 광고 <a href="#rewarded-ad" id="rewarded-ad"></a>

사용자가 직접 '광고 보기'를 선택하면 재생되는 광고예요.

* 특징: 자발적 시청, 높은 집중도
* 추천 위치: 보상이 필요한 순간 (예: 추가 혜택, 이어하기)
* 노출 수: 낮음
* eCPM: 가장 높음
* 적합한 상황: 기능 추가 제공, '광고 보고 혜택 받기' 구조

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FL0Bso3P2lem4Y8KEa54b%2Fimage.png?alt=media&amp;token=8bf4baba-97c5-46cb-903e-75b84b22c40b" alt=""><figcaption></figcaption></figure>

#### 배너 광고 <a href="#banner-ad" id="banner-ad"></a>

화면 상단이나 하단에 고정되어 계속 노출되는 광고예요.

* 특징: 항상 노출(자동으로 쌓이는 트래픽)
* 추천 위치: 메인 화면, 리스트 화면
* 노출 수: 가장 많음
* eCPM: 가장 낮음
* 적합한 상황: 사용 시간이 긴 화면, 반복해서 방문하는 화면

{% hint style="info" %}
배너 광고 영역에 다른 UI 요소가 겹치면 안 돼요

[토스 애즈 SSP 정책](https://developers-apps-in-toss.toss.im/documentation/common/monetization/iaa/interstitial-rewarded-ad#policy)에 따라 광고 영역에 버튼, 내비게이션 바 등 다른 UI 요소가 겹치면 안 돼요. 앱인토스는 화면 우측 상단에 내비게이션 바를 제공하고 있어서, 상단에 배너 광고를 두면 내비게이션 바와 겹칠 수 있어요.

* 스크롤이 없는 화면: 하단에만 배치해 주세요.
* 스크롤이 있는 화면: 중간이나 하단에만 배치해 주세요.

정책을 위반하면 [이용 제한 및 제재 조치](https://developers-apps-in-toss.toss.im/documentation/common/monetization/iaa/interstitial-rewarded-ad#usage-restrictions-and-sanctions)가 적용될 수 있어요.
{% endhint %}

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2F1VZ9Ar4FF74TJ7dPB6Yh%2Fimage.png?alt=media&amp;token=4f2c1b7e-2d6b-4581-a805-bd9ecefaac04" alt=""><figcaption></figcaption></figure>

***

### 인앱 광고의 좋은 점 <a href="#in-app-ad-benefits" id="in-app-ad-benefits"></a>

* 전면형·리워드·배너 광고를 골라, 서비스 흐름에 맞는 위치에 노출할 수 있어요.
* 광고 수익이 생겨서 바로 수익화를 시작할 수 있어요.
* 광고를 계기로 사용자가 서비스를 계속 이용하도록 유도해 리텐션을 높일 수 있어요.
* 게임 서비스에서는 '광고 보고 이어하기'로 도전하던 스테이지를 계속 플레이하게 만들어, 자연스럽게 재이용을 유도할 수 있어요.

***

### 콘솔에서 설정하기 <a href="#configure-in-console" id="configure-in-console"></a>

#### 1. 사업자 정보 등록하기

인앱 광고를 연동하려면 먼저 사업자 정보를 등록해야 해요. 사업자 정보가 등록되어 있어야 다음 단계인 약관 동의와 정산 정보 입력을 진행할 수 있어요. 등록 방법은 [가이드](https://developers-apps-in-toss.toss.im/guide/operation/register-business.md)를 참고해 주세요.

#### 2. 정산 정보 입력하기

인앱 광고를 연동하면 광고 수익이 생겨요. 수익을 정산받으려면 [정산 정보를 등록](https://developers-apps-in-toss.toss.im/guide/settlement)해야 해요. 워크스페이스의 '정보' 탭에서 정산 정보를 입력한 뒤 검토를 요청해 주세요. 검토에는 영업일 기준 평균 2\~3일이 걸려요.

{% hint style="warning" %}
**꼭 확인해 주세요**

예금주명은 통장 사본에 적힌 이름과 한 글자도 다르지 않게 입력해 주세요. 다르게 입력하면 정산이 지연될 수 있어요.
{% endhint %}

#### 3. 광고 그룹 생성하기

앱인토스 인앱 광고는 구글 애드몹 광고 정책을 따라요. 정책을 지키지 않으면 광고가 제한되거나 중단될 수 있어요.

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FaDm71gLhsrLgCIqnNoNr%2Fimage.png?alt=media&amp;token=c45366a0-08cf-433e-8341-d791bcea9228" alt=""><figcaption></figcaption></figure>

**3-1. 광고 그룹 이름**

광고 유형과 노출 위치를 함께 적으면 관리하기 쉬워요. 운영 중에는 여러 광고 그룹을 관리해야 하니, 나중에 봐도 바로 이해할 수 있게 지어 주세요.

* 예) 메인\_전면광고, 게임종료\_리워드광고

**3-2. 광고 유형**

**배너**

* 화면 상단이나 하단에 항상 떠 있는 광고예요.
* 앱을 쓰는 동안 자동으로 노출이 쌓여서 꾸준한 수익을 만들어요.
* 단, 사용자가 익숙해지면 잘 안 보게 되어 단가가 가장 낮아요.

**전면형**

* 화면 전환 시점에 전체 화면으로 등장하는 광고예요.
* 사용자가 무시할 수 없어서 배너보다 단가가 높아요.
* 레벨 클리어, 콘텐츠 전환처럼 흐름이 끊기는 순간에 넣으면 자연스러워요.

**리워드**

* 사용자가 직접 '광고 보기'를 눌러야 시작되는 광고예요.
* 보상을 받으려고 끝까지 집중해서 보기 때문에 단가가 가장 높아요.
* 아이템 지급처럼 사용자에게 이득이 되는 순간에 연결하면 효과적이에요.

**3-3. 리워드**

리워드 광고를 선택한 경우에만 입력해요. 사용자가 실제로 받는 보상 이름과 수량을 정확히 입력해 주세요. 사용자 화면에 표시되는 내용이라, 서비스에서 쓰는 용어와 같게 적는 게 좋아요.

* 예) 서비스 내 보상 단위: 기회 / 수량 및 금액: 1

**3-4. 미디에이션**

미디에이션은 여러 광고 네트워크를 연동해, 실시간으로 수익이 가장 높은 광고를 자동으로 선택하는 기술이에요. '앱 정보'에 등록한 카테고리에 맞는 광고 네트워크가 자동으로 설정돼요. 다른 카테고리로 바꿀 수 있지만, 바꾼 내용은 앱 정보에 반영되지 않고 광고 그룹을 생성할 때만 적용돼요.

등록한 후에 상세 화면에서 광고 그룹 ID를 확인할 수 있어요.

* 광고 그룹 ID는 구글에 등록되기까지 최대 2시간이 걸릴 수 있어요.
* 광고 그룹을 생성한 뒤 제공되는 광고 그룹 ID로 개발해 주세요.

***

### 자연 유입 방문자 늘리기

**자연 유입 방문자가 500명 이상이면 인앱 광고를 시작할 수 있어요.** 자연 유입 방문자는 내 앱을 직접 찾아오거나 다시 찾은 사용자예요. 내 앱이 더 많은 사용자를 만날 수 있도록, 지금 바로 해볼 수 있는 방법을 모았어요. 현재 수치는 콘솔의 ‘인앱 광고’ 메뉴의 ‘성과’ 탭에서 볼 수 있어요.

#### 1. 자연 유입 방문자란?

직접 데려오거나 다시 찾게 만든 사용자예요.

* 포함되는 경로: 전체탭, 검색, 최근 사용, 홈 화면 바로가기, 기능성 알림(거래·동의 알림 등), 토스 밖에서 들어온 방문(미니앱 공유하기 링크)
* 포함되지 않는 경로: 혜택탭·프로모션, 토스애즈 광고, 토스가 보내는 광고성 알림·추천

혜택탭으로 처음 들어온 사용자라도, 이후 포함되는 경로로 다시 방문하면 포함돼요. 자연 유입 방문자는 누적으로 산정되어, 한 번 포함되면 빠지지 않아요.

#### 2. 자연 유입 방문자를 늘리는 방법

아래 다섯 가지 방법으로 내 앱을 찾아오는 사용자를 늘려 보세요.

#### 2-1) 토스 밖에서 내 앱을 알려 주세요

아직 내 앱을 모르는 사람에게 알리는 가장 직접적인 방법이에요. 토스 밖에서 미니앱 공유하기 링크를 통해 들어온 사용자는 자연 유입에 포함돼요.

SNS에 링크를 올리면 그곳에서 바로 사용자가 들어와요. 이때 링크 미리보기 이미지(OG 이미지)에 따라 클릭률이 크게 달라져요. 앱으로 무엇을 할 수 있는지 한눈에 보이는 이미지를 만들어 보세요.

![](https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FvIk2lPJgtafSzoW19s3H%2Fimage.png?alt=media\&token=ae1cae15-c6bf-469d-a452-8910fa36acf0)

**`가이드`**

* SNS, 커뮤니티, 블로그에 앱 공유 링크를 올려 보세요.
* OG 이미지에는 앱으로 무엇을 할 수 있는지 담아 주세요.

**`체크리스트`**

* OG 이미지만 봐서는 앱으로 무엇을 할 수 있는지 알기 어렵진 않나요?

**자세한 설정 방법**

* OG 이미지를 만들려면 → [OG 이미지 가이드](https://developers-apps-in-toss.toss.im/guide/marketing/open-graph)
* 공유 링크를 만들려면 → [미니앱 공유 링크 가이드](https://developers-apps-in-toss.toss.im/documentation/common/growth/share/miniapp-share-link)

#### 2-2) 검색했을 때 내 앱이 보이게 해 주세요

사용자가 토스에서 내 앱과 관련된 단어를 검색했을 때 내 앱이 보이면, 이미 관심 있는 사용자를 바로 만날 수 있어요. 검색으로 들어온 사용자는 자연 유입에 포함돼요.

앱 이름만 봐서는 무슨 앱인지 알기 어렵거나 검색 키워드를 등록하지 않았다면, 사용자가 검색해도 내 앱을 찾을 수 없어요.

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FYeD1g9HVqvVbrcr1YQ2s%2Fimage.png?alt=media&amp;token=43390bf2-56c2-49f1-b6d5-bb1ad7736b79" alt=""><figcaption></figcaption></figure>

**`가이드`**

* 앱 이름은 무슨 앱인지 바로 알 수 있게 지어 주세요. 이름만으로 부족하면 부제로 보완해 주세요. (예: 앱 이름 ‘여행가자’, 부제 ‘특가 항공권으로 간편한 여행’)
* 콘솔에서 검색 키워드를 등록해 주세요. 사용자가 검색할 만한 단어를 넣으면 돼요.
* 상세 설명에는 핵심 기능을 분명하게 써 주세요.

**`체크리스트`**

* 앱 이름만 봐서는 무슨 앱인지 알기 어렵진 않나요?

#### 2-3) 기능성 알림으로 다시 찾아올 이유를 만들어 주세요

한 번 써본 사용자가 다시 들어오려면 계기가 필요해요. 기능성 알림이 그 계기를 만들어 줘요.

거래가 끝났을 때, 새 콘텐츠가 올라왔을 때, 잊지 말아야 할 일이 있을 때 알림을 보내면 사용자가 다시 들어와요. 알림을 눌러 들어온 사용자는 자연 유입에 포함돼요.

{% hint style="info" %}
**광고성 알림으로 들어온 사용자는 자연 유입에 포함되지 않아요. 사용자에게 꼭 필요한 정보를 담은 알림이어야 해요.**

* 결제 완료, 환불, 포인트 적립 등 거래 관련 메시지
* 배송 시작, 배송 완료, 예약 확정 등 서비스 진행 상황 메시지
* 정기 결제 예정, 서비스 만료 예정 등 이용 기간·상태 알림
  {% endhint %}

![](https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FyL7gYaNc3oBWxYwBlK80%2Fimage.png?alt=media\&token=cdc5c74c-6bf1-43be-af7a-819c360f57d1)

**`가이드`**

* 거래 완료, 새 콘텐츠, 리마인더처럼 기능성 알림을 보내 주세요.
* 알림만 보고도 ‘열어봐야겠다’ 싶은 내용을 담아 주세요.
* 알림 수신 동의는 사용자가 앱을 써보고 좋다고 느낀 뒤에 받아 주세요. 그래야 동의하는 사용자가 많아요.

**`체크리스트`**

* 앱을 써보기도 전에 알림 수신 동의부터 받고 있진 않나요?

**자세한 설정 방법**

* 기능성 알림을 보내려면 → [푸시알림 가이드](https://developers-apps-in-toss.toss.im/guide/marketing/smart-message)

#### 2-4) 홈 화면 바로가기 추가를 안내해 주세요

홈 화면에 바로가기를 추가한 사용자는 토스를 거치지 않고 바로 앱에 들어올 수 있어요. 한 번 추가하면 그 뒤로는 들어올 때마다 자연 유입에 포함돼요.

바로가기를 추가하는 사용자는 이미 앱에 관심이 있는 사람이에요. 이 사용자들이 자주 들어올수록 자연 유입이 꾸준히 쌓여요.

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2F11vb40aFSoOopazn8Xki%2Fimage.png?alt=media&amp;token=8cb017c2-dec6-4adb-a448-a007aba2b9aa" alt=""><figcaption></figcaption></figure>

**`가이드`**

* 앱 안에서 바로가기 추가를 안내해 주세요.
* 사용자가 앱을 처음 써보고 좋다고 느낀 직후에 안내하면 가장 효과적이에요.

**자세한 설정 방법**

* ‘홈 화면에 추가하기’ 기능을 확인하려면 → [내비게이션 바 설정 가이드](https://developers-apps-in-toss.toss.im/documentation/common/navigationbar#more-button-features)

#### 2-5) 프로모션으로 만난 사용자가 다시 찾아오게 해 주세요

프로모션이나 토스앱 광고로 처음 들어온 사용자는 바로 자연 유입에 포함되지 않아요. 앱이 마음에 들어서 나중에 다시 찾아오면 그때 포함돼요.

그래서 프로모션은 사용자와 처음 만나는 기회로 생각해 주세요. 첫 방문에서 핵심 기능을 써보게 하는 게 중요해요. 첫인상이 좋으면 사용자가 스스로 다시 찾아와요.

![](https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FQWXMCqVYjBjzHSMdmGIB%2Fimage.png?alt=media\&token=03a9aa5e-cbf7-4447-9f5b-1d281e0f9b57)

**`가이드`**

* 프로모션으로 들어온 사용자가 첫 방문에서 핵심 기능을 바로 써볼 수 있게 해 주세요.
* 첫 방문 뒤에도 다시 올 이유를 만들어 두세요. (예: 일일 미션, 새 콘텐츠, 알림)

**`체크리스트`**

* 첫 방문 뒤에 다시 올 이유가 없진 않나요?

**자세한 설정 방법**

* 프로모션을 만들려면 → [프로모션 가이드](https://developers-apps-in-toss.toss.im/guide/marketing/promotion)

***

### 광고 성과 높이기

**광고 성과가 좋을수록 광고 단가가 올라가고, 내 수익도 함께 높아져요.** 같은 앱이라도 광고를 어디에, 얼마나 자주 넣느냐에 따라 결과가 달라져요. 사용자도 불편하지 않고 수익도 오래 이어지도록, 꼭 알아야 할 방법과 피해야 할 실수를 함께 정리했어요. 내 미니앱 광고의 종합 점수는 콘솔에서 볼 수 있어요.

#### 1) 사용자가 오래 머무는 화면에 광고를 넣어 주세요

광고는 사용자 눈에 자연스럽게 보여야 클릭으로 이어져요. 사용자가 바로 넘기는 화면에 넣으면 노출은 되지만 클릭은 거의 없어요. 사용자가 오래 머무는 화면에서 콘텐츠 사이에 넣어야 반응이 좋아요.

클릭이 많을수록 좋을 것 같지만, **사용자가 실수로 누르게 만든 배치는 오히려 광고 성과 점수를 떨어뜨려요.** 광고를 버튼 바로 옆에 두거나 콘텐츠처럼 보이게 꾸몄다면 지금 바꿔 주세요. 광고를 보여주려고 넣은 불필요한 화면 이동도 마찬가지예요.

![](https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2F1VZ9Ar4FF74TJ7dPB6Yh%2Fimage.png?alt=media\&token=4f2c1b7e-2d6b-4581-a805-bd9ecefaac04)

**`가이드`**

* 사용자가 오래 머무는 화면에 광고를 넣어 주세요.
* 광고는 콘텐츠와 콘텐츠 사이에 넣어 주세요.
* 리워드 광고는 사용자가 보상을 원할 때 보여 주세요. (예: 결과 확인, 추가 기회)
* 전면형 광고는 화면이 바뀔 때 넣어 주세요. 앱을 연 직후나 닫을 때는 넣지 마세요.
* 광고는 콘텐츠와 확실히 구분되게 넣고, 실수로 누르기 쉬운 위치는 피해 주세요.
* 광고를 보여주려고 화면 이동을 따로 만들지 마세요.

**`체크리스트`**

* 앱을 연 직후나 닫을 때 전면형 광고가 뜨진 않나요?
* 광고가 콘텐츠처럼 보여서 구분하기 어렵진 않나요?
* 실수로 광고를 누르기 쉬운 위치에 두진 않았나요?

**자세한 설정 방법**

* 광고 유형별 배치 방법을 보려면 → [인앱 광고 가이드](https://developers-apps-in-toss.toss.im/guide/monetization/in-app-ad)

#### 2) 사용자가 오래 머물고 다시 찾아오게 해 주세요

광고를 클릭한 사용자가 앱 설치나 가입처럼 실제 행동까지 해야 광고 성과가 올라가요. 앱에 관심이 많고 자주 방문하는 사용자일수록 광고에도 잘 반응해요.

사용자가 앱에 오래 머물수록 광고를 볼 기회도 늘어나요. 콘텐츠를 꾸준히 새로 올리고 다시 올 이유를 만들면, 광고 성과도 함께 올라가요.

광고를 넣을 화면이 많을수록 좋을 것 같지만, **볼 만한 콘텐츠 없이 광고만 보여주는 화면은 광고 성과 점수를 떨어뜨려요.**

**`가이드`**

* 앱에 관심 있는 사용자를 꾸준히 모아 주세요. 자연 유입 방문자가 많을수록 유리해요.
* 콘텐츠를 꾸준히 새로 올려서 사용자가 오래 머물게 해 주세요.
* 다시 올 이유를 만들어 주세요. 다시 찾아오는 사용자가 많을수록 광고 반응도 좋아져요.
* 광고만 보여주는 화면을 만들지 말고, 볼 만한 콘텐츠부터 채워 주세요.

**`체크리스트`**

* 광고 말고는 볼 만한 콘텐츠가 없는 화면이 있진 않나요?

#### 3) 같은 광고를 너무 자주 보여주지 마세요

광고를 자주 띄울수록 수익이 늘 것 같지만, 반대예요. 같은 사용자에게 광고를 너무 자주 보여주면 사용자는 광고를 무시하게 되고, 심하면 앱을 떠나요. 광고주도 반응이 없는 노출에는 단가를 낮춰요.

**콘텐츠보다 광고가 더 많이 보이거나, 머무는 시간에 비해 광고가 너무 많으면 광고 성과 점수도 떨어져요.** 광고 횟수를 적당히 지키면 오히려 성과가 올라가요.

![](https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FeRF4hZXMTHXQMXpmXSZJ%2Fimage.png?alt=media\&token=868d6dd8-63b8-4f80-b971-f7cc504c2c69)

**`가이드`**

* 한 화면에 배너 광고를 여러 개 넣지 마세요.
* 전면형 광고는 연달아 띄우지 말고, 사이에 간격을 두세요.
* 사용자가 머무는 시간에 비해 광고가 너무 많지 않은지 확인해 주세요.

**`체크리스트`**

* 전면형 광고가 연달아 뜨진 않나요?
* 사용자가 콘텐츠보다 광고를 더 많이 보고 있진 않나요?

***

### 광고 운영 정책 <a href="#policy" id="policy"></a>

#### 인앱 광고 수익화 정책

앱을 잘 만들고 꾸준히 관리하는 미니앱이 더 좋은 광고 수익으로 이어질 수 있도록, 12월 26일부터 새로운 광고 운영 기준을 적용해요.

**광고 생성 조건**

자연 유입 방문자 500명을 모으면 인앱 광고를 시작할 수 있어요.

* 자연 유입 방문자는 직접 데려오거나 다시 찾게 만든 사용자예요.
* 게임·앱테크·일반 미니앱 모두 같은 기준이에요.
* 500명이 되면 콘솔에서 바로 광고를 시작할 수 있어요.
* 콘솔 인앱 광고 메뉴에서 현재 수치를 확인할 수 있어요.

**자연 유입 방문자 산정 기준**

* 포함되는 경로: 전체탭, 검색, 최근 사용, 홈 화면 바로가기, 기능성 알림(거래·동의 알림 등), 토스 밖에서 들어온 방문(미니앱 공유하기 링크)
* 포함되지 않는 경로: 혜택탭·프로모션, 토스애즈 광고, 토스가 보내는 광고성 알림·추천
* 혜택탭으로 처음 들어온 사용자라도, 이후 포함되는 경로로 다시 방문하면 자연 유입 방문자에 포함돼요.
* 자연 유입 방문자는 누적으로 산정되어, 한 번 포함되면 빠지지 않아요.

게임 예외 : 다른 플랫폼에서 광고 수익을 낸 이력을 증빙한 게임사의 신규 게임은, 심사를 거쳐 광고 생성 조건 없이 바로 광고를 시작할 수 있어요.

※ 2027년 1월 3일부터 게임 예외 항목이 삭제돼요. 이후에는 게임 미니앱도 비게임과 동일하게 광고 생성 조건(자연 유입 방문자 기준)을 충족한 뒤 광고를 시작할 수 있어요.

**기존 광고 제한**

생성 조건 신설에 따라 자연 유입 방문자 500명에 아직 못 미치는 미니앱은 12월 26일에 광고가 제한돼요. 12월 26일까지 약 30일이 있고, 그 안에 500명을 채우면 광고를 계속 운영할 수 있어요.

* 콘솔에서 현재 수치와 제한 대상 여부를 확인할 수 있어요.
* 12월 26일까지 발생한 광고 수익은 평소대로 정산돼요.
* 제한된 뒤에도 500명을 채우면 언제든 다시 시작할 수 있어요.

**광고 품질 정책**

광고를 시작한 뒤에도 광고 품질을 일정 기준 이상으로 유지해야 해요. 광고 품질이 낮은 상태가 이어지면 해당 미니앱의 모든 광고 지면 및 광고 생성 권한이 30일간 중단될 수 있어요. 30일이 지나면 자동으로 다시 시작돼요.

아래 기준을 고려하여 광고 품질을 일정 수준\* 이상으로 유지해 주세요.

* **광고 배치:** 사용자가 자연스럽게 반응할 수 있는 위치에 광고를 배치해 주세요.
* **노출 빈도:** 같은 사용자에게 광고가 너무 자주 노출되어 이탈로 이어지지 않도록 해주세요.
* **사용자 품질:** 앱에 관심을 갖고 꾸준히 방문하는 사용자가 충분히 모여서, 광고가 자연스럽게 소비되도록 해주세요.

\*12월 26일 이후 콘솔에서 기준 점수와 내 미니앱의 광고 품질 점수를 확인할 수 있어요. 개선이 필요한 경우 어떤 항목이 부족한지, 어떻게 개선하면 되는지도 함께 안내해요.

**아래 행위는 광고 품질 점수를 떨어뜨려요.**

**앱 콘텐츠**

* 실질적인 콘텐츠 없이 광고 노출만을 목적으로 화면을 구성하는 행위
* 콘텐츠보다 광고가 더 많은 비중을 차지하는 행위
* 광고를 보기 위해 불필요한 화면 전환을 유도하는 행위

**노출 빈도**

* 같은 사용자에게 과도하게 광고를 반복 노출하는 행위
* 사용자 체류 시간 대비 광고 노출 비율이 과도한 행위

**광고 배치**

* 사용자가 의도치 않게 광고를 클릭하도록 유도하는 위치에 배치하는 행위
* 앱 콘텐츠와 구분이 어려운 형태로 광고를 배치하는 행위
* 앱 실행 직후나 종료 시점에 전면 광고를 노출하는 행위

**광고 품질 기준 미달 시 이용 제한 절차**

개선이 필요하면 콘솔과 이메일로 안내해요. 안내에 따라 개선하면 정상으로 돌아와요.

**1단계: 경고**

* 콘솔과 이메일로 어떤 항목이 미달인지, 어떻게 개선하면 되는지 안내해요.
* 경고 기간에도 기존 광고는 그대로 노출돼요.

**2단계: 30일 간 미니앱 광고 중단 및 생성 권한 회수**

* 경고(1단계) 이후 개선되지 않고 광고 품질이 낮은 상태가 계속되면 해당 미니앱의 모든 광고와 생성 권한이 30일간 중단돼요.
* 30일이 지나면 광고와 생성 권한이 자동으로 다시 시작돼요.
* 1년 안에 두 번째 중단을 받으면 재개까지 90일이 걸려요.
* 콘솔과 이메일로 어떤 항목이 미달인지, 어떻게 개선하면 되는지 안내해요.
* 경고 기간에도 기존 광고는 그대로 노출돼요.

***

#### 토스애즈 SSP 정책 <a href="#ssp" id="ssp"></a>

아래 정책을 반드시 지켜 주세요. 위반하면 광고 노출이 제한될 수 있어요.

이 정책에 적혀 있지 않은 경우라도, **광고 노출·클릭·성과를 인위적으로 유도하거나 사용자가 오해하게 만드는 행위는 정책 위반으로 볼 수 있어요.**

정책 위반으로 서비스가 종료되면, 모든 파트너사는 서비스 종료 정책을 지켜야 해요.

| 유형              | 금지 행위                                                                                  | 구체적 예시                                                                                                                                                                                                                                                                                                                                                                                                            | 정책 기준                                                                                                                                    |
| --------------- | -------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------- |
| UI/UX 품질 저하     | 광고와 콘텐츠의 구분을 불명확하게 하거나, 사용자 의도와 무관한 광고 소비 또는 클릭을 유도하거나, 정상적인 서비스 이용을 방해하도록 UI를 구성하는 행위 | <ul><li>"추천 서비스", "금융 팁" 등으로 광고를 위장</li><li>Toss Ads 가이드 외 광고 단위의 색상·글꼴 변경</li><li>광고의 타이틀·라벨·CTA 문구 및 디자인 임의 수정</li><li>사용자 상호작용 요소(버튼, 게임 플레이 영역 등)와 인접하게 광고를 배치하여 의도치 않은 클릭이 발생하도록 하는 구조</li><li>동일 화면에 동일 포맷 광고를 2개 이상 배치하는 경우</li><li>사용자가 정상적으로 화면을 종료하거나 이전 화면으로 이동하기 어렵게 하는 막다른(Dead-end) 구조</li><li>광고와 서비스 CTA의 기능을 사용자가 구분하기 어렵게 구성한 구조</li><li>서비스의 정상적인 이용에 필요한 CTA를 인지하거나 접근하기 어렵게 구성한 구조</li></ul> | <ul><li>광고는 반드시 "Ad" 표기를 유지해야 함</li><li>모든 광고 UI는 web-base 표준 컴포넌트를 사용해야 함</li><li>광고 성과를 인위적으로 유도하거나 사용자 경험을 저해하는 UI/UX 구성 금지</li></ul> |
| 광고 호출 동작 변조     | SDK 기본 이벤트 흐름이나 광고 호출 방식을 변경하거나 우회하는 행위                                                | <ul><li>SDK Click / Impression 이벤트 변조</li><li>광고 SDK를 거치지 않고 자체 로직으로 광고를 호출하거나 SDK 이벤트를 우회하여 구현하는 경우</li><li>Back 버튼을 차단하거나 비정상적으로 제어하여 사용자의 정상적인 화면 종료 또는 이전 화면 이동을 방해하는 경우</li></ul>                                                                                                                                                                                                                            | <ul><li>SDK 기본 이벤트(Click / Impression) 구조 변조 금지</li><li>SDK 외부 API 호출 불가</li></ul>                                                       |
| 비정상 트래픽 및 성과 조작 | 자동화 또는 인위적 방식으로 트래픽 및 광고 성과를 왜곡하는 행위                                                   | <ul><li>광고 영역을 주기적으로 Refresh 처리</li><li>인위적으로 성과(클릭·노출 등)를 발생시키는 활동</li></ul>                                                                                                                                                                                                                                                                                                                                     | <ul><li>트래픽 품질 기반의 비정상 패턴이 확인될 경우 광고 제한, 제재, 정산 보류</li></ul>                                                                             |
| 보상·참여형 클릭 유도    | 광고 클릭과 동시에 보상 또는 혜택을 제공하는 행위                                                           | <ul><li>"광고 클릭 즉시 리워드 제공"</li><li>"광고 클릭하면 포인트 제공"</li></ul>                                                                                                                                                                                                                                                                                                                                                      | <ul><li>광고 소비를 보상과 직접 연결하는 구조 금지</li><li>클릭 보상성 문구·이벤트 연동 금지</li></ul>                                                                   |
| 광고 은닉 또는 겹침     | 광고를 의도적으로 숨기거나 다른 UI 요소에 가려 사용자가 광고의 존재를 명확히 인지하기 어렵게 만드는 행위                           | <p>• 투명 광고</p><p>• 다른 카드 UI 뒤에 광고 DOM 삽입</p>                                                                                                                                                                                                                                                                                                                                                                      | • 광고는 노출 상태가 명확히 확인 가능해야 함                                                                                                               |

#### UX / Product Principle 운영 원칙

광고도 토스의 UX 원칙을 따라야 해요.

| **Toss Principle**             | **적용 기준**                                        | **예시**                     |
| ------------------------------ | ------------------------------------------------ | -------------------------- |
| **Simplicity**                 | 광고는 명료해야 하며, 추가 설명 없이 의미를 이해할 수 있어야 함            | "지금 보기", "광고 보기" 등 명확한 CTA |
| **Clear Action**               | 광고 클릭 후 어떤 행동이 발생할지 사용자가 예측 가능해야 함               | 외부 이동 시 고지 문구 제공           |
| **No Deception (UX Red Rule)** | 광고가 예상하지 못한 순간, 형태, 위치에서 등장하거나 사용자를 오인하게 해서는 안 됨 | 광고를 콘텐츠처럼 위장하는 경우          |
| **Value First**                | 광고는 고객의 서비스 목표를 방해하지 않아야 함                       | 결제/계좌 개설 흐름 중 광고 삽입 금지     |

#### 이용 제한 및 제재 조치 <a href="#usage-restrictions-and-sanctions" id="usage-restrictions-and-sanctions"></a>

앱인토스 광고 지면이나 서비스가 이 정책을 위반하면 제재를 받을 수 있어요.

**제한 절차**

제한 조치는 원칙적으로 위반이 쌓인 정도에 따라 단계적으로 적용돼요. 위반의 유형이나 심각성에 따라서는, 한 번의 위반만으로도 즉시 30일 이용 제한이나 영구 이용 제한이 적용될 수 있어요.

※ 동시에 확인된 위반은 위반 슬롯 개수와 관계없이 1번 위반으로 처리돼요. 이후에 위반이 따로 확인되면 위반 횟수가 쌓여요.

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FiZAudqFbnEWYw9qIXYSc%2Fimage.png?alt=media&amp;token=d3692019-3aa9-45dd-93ba-ddb81a459fb6" alt=""><figcaption></figcaption></figure>

**부당 수익 처리**

정책 위반, 무효 트래픽, 그 밖의 부정한 방식으로 생긴 수익은 부당 수익으로 볼 수 있어요.

부당 수익이 확인되면 그 금액은 지급이 보류되거나 거절될 수 있어요. 이미 지급된 금액도 환수될 수 있어요.

**이의제기 절차**

* 이용 제한 통지를 받으면 **30일 이내에 이의제기를 신청**할 수 있어요.
  * 이의제기 자료는 채널톡으로 제출할 수 있어요.
* 제출한 자료는 내부 기준에 따라 검토하고, 필요하면 추가 자료를 요청할 수 있어요.
  * 검토에는 영업일 기준 약 1주일이 걸릴 수 있어요.
  * 이의제기는 **제재가 적절했는지를 중심으로 검토**해요. 위반 사항을 수정했거나 재발 방지 계획을 냈다는 사실만으로는 제재가 풀리지 않아요.
  * 제출한 자료로 제재의 근거가 된 위반 사실이 인정되지 않거나, 제재 판단에 명백한 오류가 있다고 확인되면 제재가 풀릴 수 있어요.
* 반복되거나 중대한 위반은 서비스 이용이 영구적으로 제한될 수 있어요.

***

### 개발 연동하기 <a href="#developer-integration" id="developer-integration"></a>

{% hint style="warning" %}
**광고가 노출되지 않아도 미니앱은 정상적으로 동작해야 해요**

광고 재고 부족, 네트워크 오류 등으로 광고를 받지 못하거나 표시하지 못할 수 있어요. 이런 경우에도 사용자가 미니앱의 기본 기능을 계속 이용할 수 있도록 처리해 주세요.

* 광고 로딩을 무한히 기다리게 하거나, 광고 실패 때문에 화면 이동과 기본 기능 이용을 막지 마세요.
* 광고를 불러오거나 표시하는 데 실패하면 로딩 상태를 해제하고, 사용자가 다음 동작을 선택할 수 있게 해 주세요.
* 리워드 광고를 보여줄 수 없다면 상황을 안내하고, 사용자가 나중에 다시 시도하거나 다른 기능을 이용할 수 있게 해 주세요.
  {% endhint %}

사용자에게 광고가 너무 자주 노출되지 않도록 주의해 주세요.

인앱 광고 테스트는 반드시 테스트용 ID를 써야 해요. 운영 ID를 쓰면 제재를 받을 수 있어요.

광고가 재생되는 동안 앱 사운드는 잠시 멈추고, 광고가 끝나면 자동으로 다시 재생되도록 처리해 주세요.

[전면형/보상형 광고 전면형·보상형 광고 로드 및 표시 API와 SDK 연동 방법](https://developers-apps-in-toss.toss.im/documentation/common/monetization/iaa/interstitial-rewarded-ad.md)

[배너 광고(WebView) WebView 배너 광고 SDK 초기화, 부착, 이벤트 콜백 API](https://developers-apps-in-toss.toss.im/documentation/common/monetization/iaa/web-banner.md)

[배너 광고(React Native) React Native 배너 광고 InlineAd 컴포넌트 사용법](https://developers-apps-in-toss.toss.im/documentation/common/monetization/iaa/rn-banner.md)

***

### 광고 성과 및 정산 내역 확인하기 <a href="#check-ad-performance-and-settlement" id="check-ad-performance-and-settlement"></a>

기간과 운영체제(OS)를 선택해 아래 항목을 확인할 수 있어요.

* 총 광고 노출 수, eCPM, 총 예상 수익
* 성과 데이터는 매일 오전 10시에 업데이트돼요.

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2F5Ra1F8W08TFFj8Ft3uEu%2Fimage.png?alt=media&amp;token=caf68c0c-0e17-48d0-8576-95592443fce5" alt=""><figcaption></figcaption></figure>

**정산 내역**

* 매월 1일부터 말일까지의 수익은 다음 달 1일에 업데이트돼요.
* 다음 달 1일에 확정된 수익은 그달 말일에 입금돼요.

정산 구조는 [가이드](https://developers-apps-in-toss.toss.im/guide/settlement.md#in-app-ad-settlement-structure)를 참고해 주세요.

***

### 광고 분석하기 <a href="#ad-analytics" id="ad-analytics"></a>

내 미니앱의 광고가 올바르게 노출되고 있는지, 광고 빈도와 eCPM 추이를 확인할 수 있어요. 광고를 너무 많이 보여주고 있진 않은지, 어떤 광고 유형이 수익에 효과적인지 데이터로 확인해 보세요.

{% hint style="info" %}
**참고해 주세요**

분석 탭은 SDK 2.7.0 이상으로 업데이트해야 실제 데이터를 볼 수 있어요. 데이터는 SDK 업데이트 이후부터 쌓이니, SDK 업데이트를 먼저 진행해 주세요.
{% endhint %}

#### 광고 노출 현황 <a href="#ad-impression-status" id="ad-impression-status"></a>

광고가 요청부터 노출까지 각 단계에 얼마나 도달했는지 확인할 수 있어요.

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FEymovovTV4PbTtcBOVBE%2Fimage.png?alt=media&amp;token=76161096-7e8b-49e5-8a2a-3092e5e26e2a" alt=""><figcaption></figcaption></figure>

| 단계    | 설명                             |
| ----- | ------------------------------ |
| 광고 요청 | 앱에서 광고 서버로 광고를 요청한 횟수예요.       |
| 광고 수신 | 광고 서버에서 광고를 정상적으로 받아온 횟수예요.    |
| 노출 시도 | 받아온 광고를 사용자 화면에 띄우려고 시도한 횟수예요. |
| 노출 성공 | 사용자 화면에 실제로 광고가 노출된 횟수예요.      |

{% hint style="info" %}
**이렇게 활용해 보세요**

* 광고 요청 대비 수신이 낮다면: 광고 네트워크에 채울 광고가 부족한 상태(No Fill)일 수 있어요.
* 수신 대비 노출 시도가 낮다면: 광고를 받아왔지만 실제로 보여주지 않는 경우예요. `load`와 `show` 호출 타이밍을 확인해 주세요.
* 노출 시도 대비 성공이 낮다면: 광고를 그리는 과정에서 실패가 나고 있어요. SDK 버전이나 호출 순서를 점검해 주세요.
  {% endhint %}

#### 광고 노출 빈도 및 eCPM

광고 유형별(배너·전면형·리워드) 노출 빈도와 eCPM 추이를 함께 확인할 수 있어요.

* 막대그래프 (왼쪽 Y축): 사용자당 하루 평균 광고 노출 횟수 (광고 유형별)
* 꺾은선 그래프 (오른쪽 Y축): eCPM (원 단위)

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2F92brkFrbxxR7iThOjlxJ%2Fimage.png?alt=media&amp;token=0e4c2434-2f75-4c68-ae11-29541e7f62f6" alt=""><figcaption></figcaption></figure>

{% hint style="info" %}
**이렇게 활용해 보세요**

* 노출 빈도가 올라갔는데 eCPM이 떨어졌다면, 광고 피로도가 원인일 수 있어요.
* 리워드 광고의 eCPM이 다른 유형보다 높다면, 리워드 광고 비중을 늘려보는 것도 방법이에요.
* 'OS별로 보기'를 켜면 iOS와 Android의 성과 차이를 확인할 수 있어요.
  {% endhint %}

#### 광고 노출 비중 및 eCPM

앱 사용 시간 대비 광고 노출이 차지하는 비중과 eCPM 추이를 함께 확인할 수 있어요.

* 막대그래프 (왼쪽 Y축): 광고 유형별 노출 비중 (%)
* 꺾은선 그래프 (오른쪽 Y축): eCPM (원 단위)

<figure><img src="https://3177177630-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2F8pQgXiR5QAzduV54W8Om%2Fuploads%2FcEa0QDDCUCqI2wMPpNBm%2Fimage.png?alt=media&amp;token=91955b61-1656-4dbc-b09d-26674986f31c" alt=""><figcaption></figcaption></figure>

{% hint style="info" %}
**이렇게 활용해 보세요**

* 광고 노출 비중은 전체 체류 시간 대비 광고 노출 시간이 차지하는 비율이에요.
* 광고 비중이 너무 높으면 사용자 경험이 나빠져 이탈이 늘 수 있어요.
* 비중 대비 eCPM이 낮은 광고 유형이 있다면, 그 유형의 배치를 줄이고 eCPM이 높은 유형으로 바꿔 보세요.
* 보통 리워드 광고는 비중이 적어도 eCPM이 높고, 배너 광고는 비중이 높아도 eCPM이 낮아요.
* 배너 광고는 아직 지원되지 않아요.
  {% endhint %}


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://developers-apps-in-toss.toss.im/guide/monetization/in-app-ad.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.