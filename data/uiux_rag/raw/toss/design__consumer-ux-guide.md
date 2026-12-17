# UI/UX 가이드

이 문서는 앱인토스 미니앱을 디자인하고 개발할 때 지켜야 할 UI/UX 기준을 한 곳에 모은 가이드예요.

브랜드 로고·이름 설정 방법부터 다크패턴 방지 정책, UX 라이팅 원칙, 그래픽 리소스 활용법, 해상도 설계 기준까지 순서대로 안내해요. 서비스를 출시하기 전에 각 항목을 꼼꼼히 확인하고 적용해 주세요.

기준을 지키지 않았거나 다크패턴이 확인되면 검수가 승인되지 않고, 출시 후에 확인된 경우에도 서비스 노출이 제한되거나 중단될 수 있어요.

***

### 미니앱 브랜딩 가이드

앱인토스 서비스가 토스와 명확히 구분되는 브랜드 경험을 전달할 수 있도록 준비한 기준들이에요. 사용자가 토스와 앱인토스를 혼동하지 않도록 하는 데 중요한 기준이니, 꼭 가이드를 읽고 지켜주세요.

***

**1. 브랜드 로고 / 이름**

브랜드 로고와 브랜드 이름을 토스와 앱인토스 화면 곳곳에 노출해 사용자가 브랜드를 분명하게 인지할 수 있게 해요.

**브랜드 로고**

파트너사의 로고는 전체탭, 혜택탭, 푸시, 알림, 내비게이션, 브릿지에 보여져요. 아래에 첨부된 이미지 또는 일러스트 파일을 반드시 사용해 로고를 제작해 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FgoQLBj6ToWx8HhNOxhrR%2Fimage.png?alt=media&#x26;token=f815fc0a-13b8-48ee-baeb-7f3640a5e035" alt=""><figcaption></figcaption></figure>

로고 제작과 적용 시 다음 기준을 지켜주세요.

* 크기는 600×600px의 각진 정사각형이어야 해요. 모서리가 둥근 형태는 사용할 수 없어요.
* 로고 뒤에는 반드시 배경이 있어야 하며, 라이트 모드와 다크 모드 모두에서 잘 보이는 배경 색상을 사용해요.
* 애니팡처럼 로고 자체에 배경이 포함된 경우에는 이미지를 600×600px 영역에 꽉 차게 배치해요.
* 앱인토스 콘솔에 로고 파일을 업로드해요.
* SDK 2.x는 `granite.config.ts` 파일의 `brand.icon` 속성(React Native는 `appsInToss` 함수의 `brand.icon`)에 동일한 로고 링크를 입력해요. SDK 3.x의 `brand`에는 `icon`이 없어서 설정 파일에는 입력하지 않아요.

**브랜드 이름**

브랜드 이름은 전체 탭, 혜택 탭, 푸시, 알림, 내비게이션, 브릿지에 노출돼요. 특별한 이유가 없다면 한글로 작성해 주세요. 예를 들면 `토스`는 가능하지만 `Toss`는 권장하지 않아요.

* 앱인토스 콘솔에 브랜드 이름을 입력해요.
* SDK 2.x는 `granite.config.ts` 파일의 `brand.displayName` 속성(React Native는 `appsInToss` 함수의 `brand.displayName`)에 동일한 브랜드 이름을 입력해요. SDK 3.x의 `brand`에는 `displayName`이 없어서 설정 파일에는 입력하지 않아요.

***

**2. 내비게이션 바**

내비게이션 바는 화면 상단에 고정되는 영역으로, 앱인토스 전용 컴포넌트를 제공해요. 입점하는 서비스의 유형에 따라 아래 가이드를 참고해 내비게이션 바를 설정해 주세요.

* 게임 가이드
* 비게임 가이드

***

**3. 탭바**

탭바는 필수 컴포넌트는 아니에요. 다만 탭바가 필요하다면, 반드시 토스에서 제공하는 플로팅 형태의 탭바를 사용해서 직접 구현해야 해요.

자체 UI를 사용하더라도 탭바만큼은 제공된 형태에 맞춰 구현해 주세요. 토스 메인 화면의 기본 하단 탭과 형태가 겹치면, 사용자가 현재 위치를 헷갈릴 수 있기 때문이에요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FTRnoQbESHiTi4FyB103B%2Fimage.png?alt=media&#x26;token=b22caa63-02b3-4f61-be10-4407c9305688" alt=""><figcaption></figcaption></figure>

탭바 설정 시 다음 기준을 지켜주세요.

* 탭 개수는 최소 2개, 최대 5개까지 사용할 수 있어요.
* 토스에서 제공하는 플로팅 형태를 유지해야 해요.

***

### 다크패턴 방지 정책

토스 사용자는 어디서든 일관되고 신뢰할 수 있는 사용 경험을 기대해요. 서비스마다 기준이 달라지면 사용자는 혼란을 느끼고, 이는 서비스 전반에 대한 신뢰 저하로 이어질 수 있어요.\
UX 가이드라인은 창의성을 제한하기 위한 규칙이 아니라, 사용자에게 예측 가능하고 편리한 경험을 제공하기 위한 최소한의 기준이에요.

이를 위해 토스는 반드시 지켜야 할 최소한의 사용 경험 기준을 정했고, 아래 사례들은 이 기준을 벗어난 치명적인 사용성 오류로, 앱인토스 서비스로 출시할 수 없는 경우에 해당해요.

***

**1. 서비스에 진입하자마자 바텀시트가 뜨는 경우**

서비스에 들어오자마자 사용자가 기대한 화면 대신 **전면을 가로막는 광고성 바텀시트**가 노출되는 경우예요.\
알림 동의를 요청하는 바텀시트도 여기에 포함돼요.

사용자는 서비스에 진입한 순간, 자신이 의도한 목적을 바로 수행할 수 있기를 기대해요.\
이때 예상하지 못한 인터럽트가 나타나면 몰입이 끊기고, 서비스를 바로 이탈할 가능성이 높아져요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2F4FgE4c6kLAuVONI1p0qh%2Fimage.png?alt=media&#x26;token=6bde490c-91a9-42ce-baca-248baeb80791" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2F8oUcDjrNuggnxQt6HVpK%2Fimage.png?alt=media&#x26;token=d9518749-7c97-4915-9052-ac2f2c4a8104" alt=""><figcaption></figcaption></figure>

***

**2. 뒤로 가기 버튼을 눌렀을 때, 이전 화면을 막는 바텀시트가 뜨는 경우**

사용자가 이전 화면으로 돌아가 다른 서비스를 탐색하려는 순간, 예상과 달리 **알림 동의를 유도하는 바텀시트가 노출되는 경우**를 말해요.

이탈을 막기 위해 의도적으로 설계된 추가 인터럽트는 사용자에게 자율성이 침해된다는 인상을 줄 수 있어요. 이 경험은 서비스에 대한 신뢰를 떨어뜨릴 수 있어요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Fvin9MSRY1yD0YwkyilSA%2Fimage.png?alt=media&#x26;token=4b42f569-fddf-432a-805b-2ec441257f04" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FKOL16Sm3jWp6RetmgLwy%2Fimage.png?alt=media&#x26;token=e73dfec3-723e-4792-8cda-e8e6ffc5a147" alt=""><figcaption></figcaption></figure>

***

**3. 나갈 수 있는 선택지가 없는 경우**

파트너사가 유도한 CTA를 선택하는 것 외에는 사용자가 다른 선택을 할 수 없는 구조를 의미해요. 이처럼 거절할 수 없는 설계는 사용자에게 강제적으로 느껴질 수 있어요. 결과적으로 서비스에 대한 반감과 불신으로 이어질 가능성이 높아요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2F6N4kMhYWveHL5RezuVZF%2Fimage.png?alt=media&#x26;token=2f03084e-1e40-40c2-93c5-46222b72412c" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2F0kfleL9R4fvBmCwifBg1%2Fimage.png?alt=media&#x26;token=2b977eee-a998-4be7-9990-b3f325181565" alt=""><figcaption></figcaption></figure>

***

**4. 예상하지 못한 순간에 광고가 노출되는 경우**

사용자가 아이템을 받기 위해 메뉴를 선택했는데, 예상과 달리 **전면 광고가 노출되는 경우**예요.

사용 흐름 중 갑작스럽게 등장하는 광고는 몰입을 방해하고, 서비스와 브랜드에 대한 불쾌한 인상을 남길 수 있어요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FPkW3YuNsr942y5V4MgH7%2Fimage.png?alt=media&#x26;token=9ca58826-3a6d-44d6-a3b3-9f689cf32232" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FLBjNQuMVWC1eNJx21C5H%2Fimage.png?alt=media&#x26;token=5b7a7d38-55d7-44a3-bc66-d672d15d44b5" alt=""><figcaption></figcaption></figure>

***

**5. CTA 버튼만 보고 다음 행동을 예상할 수 없는 경우**

화면에서 이미 설명한 가치를 CTA에 똑같이 반복해서, 버튼을 눌렀을 때 어떤 화면이나 행동으로 이어지는지 알 수 없는 경우예요.

CTA는 사용자가 다음에 무엇을 하게 되는지 명확하게 알려주는 장치예요. 버튼 라벨이 모호하거나 설명만 반복하면 사용자는 클릭 결과를 예측하지 못해 불안함을 느껴요. 이 불안함은 클릭을 망설이게 만들고, 결국 전환율 저하로 이어질 수 있어요.

또한 CTA 위에 과장되거나 중복된 보조 설명을 함께 노출하면 버튼의 역할이 흐려지고, 사용자에게 혼란을 줄 수 있어요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FNpastgGNaXESGtvg1WAV%2Fimage.png?alt=media&#x26;token=6ec34f4c-ae7a-4ee9-9ed4-eaa44f1e1ec6" alt=""><figcaption></figcaption></figure>

***

### UX 라이팅

본 가이드라인은 토스 앱의 보이스톤을 적용한 문구를 쓸 수 있도록 제공된 지침이에요.\
아래 가이드라인을 지켜주세요.

***

**1. 해요체**

제품 안의 모든 문구는 '해요체'로 써요.\
**일관성 있는 사용자 경험을 만들 수 있도록 상황, 맥락을 불문하고 모든 문구에 해요체를 적용해주세요.**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Fs3xrPf3sMIfvD0GcplCY%2Fimage.png?alt=media&#x26;token=9585da2d-d7de-4b44-b36a-f887513423ed" alt=""><figcaption></figcaption></figure>

***

**2. 능동적 말하기**

제품 안에서 최대한 **능동형 문장**을 써주세요. 수동형 문장은 특정 상황에서만 쓰는 게 좋아요.

**`됐어요` → `했어요`**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FVJgrA6cCYGQmRwWX0P77%2Fimage.png?alt=media&#x26;token=8f0c9812-f285-42c1-b1f5-88e7e8c8312f" alt=""><figcaption></figcaption></figure>

**'\~었' 빼기**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Fsag4ihC5KMbu4vuB7xyy%2Fimage.png?alt=media&#x26;token=2d401000-8a56-4771-a4ba-194eec9f758a" alt=""><figcaption></figcaption></figure>

**동사 바꿔쓰기**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FPAOQrSa96BeC9pk5gPhn%2Fimage.png?alt=media&#x26;token=60226254-77e1-4498-82d8-002f17007cbd" alt=""><figcaption></figcaption></figure>

***

**3. 긍정적 말하기**

제품 안에서 부정적 커뮤니케이션을 최대한 줄이고 긍정형 문장을 써주세요. 예 : 안 돼요, 없어요 (X) → \~하면 할 수 있어요 (O)

**없어요 → 있어요**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FNZ7dqymQvCfeLlEbLUkP%2Fimage.png?alt=media&#x26;token=432a21ab-6e42-41a2-b69d-48b731e6dc08" alt=""><figcaption></figcaption></figure>

**에러 메시지**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FsCRlrlMNHUICEYrSE2sc%2Fimage.png?alt=media&#x26;token=44c64283-11cf-45b2-acd6-c038165ee41f" alt=""><figcaption></figcaption></figure>

{% hint style="info" %}
**다이얼로그 왼쪽 버튼은 \[닫기]**

다이얼로그 왼쪽 버튼은 **닫기**로 문구를 통일해요. **취소**는 사용자가 하고 있는 작업이 취소된다고 오해할 수 있어 쓰지 않아요.
{% endhint %}

**혜택을 받을 수 없을 때**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FDJwkWhJ89uj6NCj6fBPM%2Fimage.png?alt=media&#x26;token=d2bfcb48-d54d-4b07-a2a4-243f6d1bac84" alt=""><figcaption></figcaption></figure>

**혜택 대상 안내**

**서비스는 쓸 수 있지만, 특정 혜택은 받을 수 없을 때 → 긍정형 문장**\
사용자는 스캔하기 때문에 제품 전체를 쓸 수 없다고 이해하기 쉬워요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Fabk1sVHMdATa0BdaUUCN%2Fimage.png?alt=media&#x26;token=c4ffae46-0704-4b4e-9b23-5777760581d7" alt=""><figcaption></figcaption></figure>

***

**4. 캐주얼한 경어**

제품 안에서 '`~시겠어요?`', '`시나요?`', '`~께`' 같은 과도한 경어를 쓰지 않아요. 최대한 캐주얼하고 친근한 말투를 쓰는 게 좋아요.

**동사에서 '\~시' 빼기**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FZ5kKRNRJkoXbqJqvF9TW%2Fimage.png?alt=media&#x26;token=5f68f008-bcfb-490e-bdb0-d55248af139b" alt=""><figcaption></figcaption></figure>

**'`계시다`' → '`있다`'**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Fi1BdEwa8qqlnYezlU0Cc%2Fimage.png?alt=media&#x26;token=0fc0914f-b20f-4107-97a9-dc9f1f1371aa" alt=""><figcaption></figcaption></figure>

**'`여쭈다`' → '`확인하다`, `묻다`'**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FpbXOokR14nz8oFPa17US%2Fimage.png?alt=media&#x26;token=c1fabe50-b117-4216-9e1f-0ce800afd34e" alt=""><figcaption></figcaption></figure>

**'`께`' → '`에게`'**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FVrpOe0dAV50dqCs8jt0f%2Fimage.png?alt=media&#x26;token=694ea0ec-e661-40ee-891b-af07fdd9fc8f" alt=""><figcaption></figcaption></figure>

**경어를 뺐을 때 어색한 경우**

사용자의 정보를 받는 질문에서 기계적으로 '`~시`'를 뺐을 때 문장이 어색할 수 있어요.\
**파악하고 싶은 정보를 '주어'로 써서 문장을 새롭게 써보세요.**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2F4xeEnYrBVj65wyAs6Kdf%2Fimage.png?alt=media&#x26;token=4964f484-664d-4cad-b51c-4b359a30667f" alt=""><figcaption></figcaption></figure>

***

**5. '`{명사} + {명사}`' 쓰지 않기**

**한자어 풀어쓰기**

한자어 명사를 풀어서 동사 형태로 쓸 수 있어요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FF1AFeVcSQ97d1e5vOW6r%2Fimage.png?alt=media&#x26;token=2b742870-af38-4d1c-825c-b3a86520450e" alt=""><figcaption></figcaption></figure>

**한자어를 풀어쓰기 어려울 경우**

'`{명사}가 {명사}해서`' 형태로만 풀어줘도 더 캐주얼하게 쓸 수 있어요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FroJcLns5yrT0vi4r9b27%2Fimage.png?alt=media&#x26;token=41fe6ea9-4a19-4f9c-a970-936432277eea" alt=""><figcaption></figcaption></figure>

***

**예외 규칙**

<details>

<summary><strong>수동형 문장을 써도 되는 경우</strong></summary>

수동형 문장이 더 명확 하고 간결한 커뮤니케이션을 만드는 때도 있어요. 수동형으로 더 좋은 문장을 쓸 수 있는 사례를 알려드릴게요

**⚠️ 서비스 종료, 기간 만료**

**수동형 문장**으로 쓰면

{% code collapsedlinecount="10" %}

```
<ul>
<li>주어(종료 서비스, 기간 등)를 강조할 수 있어요.</li>
<li>'종료'와 '만료'의 뉘앙스를 정확히 전달할 수 있어요.</li>
</ul>
```

{% endcode %}

**주기적으로 종료가 반복되는 제품에는 '`종료돼요`'를 쓰지 않아요.**

**⚠️ 사용자에게 미치는 영향을 알려줄 때**

(주요 동사 : 연체, 해지, 적용 등)**수동형 문장**으로 쓰면

{% code collapsedlinecount="10" %}

```
<ul>
<li><strong>인과 관계</strong>를 명확하게 설명해요. '사용자의 행동에 의해 따라오는 결과'라는 점을 알려줄 수 있어요.</li>
</ul>
```

{% endcode %}

**⚠️ 사용자 안심**

**수동형 문장**으로 쓰면

{% code collapsedlinecount="10" %}

```
<ul>
<li>'정보 수집 안내' 등의 민감한 상황에서 사용자를 안심하게 할 수 있어요.</li>
</ul>
```

{% endcode %}

**⚠️ `되어요` (X) → `돼요` (O)**

모바일 화면의 좁은 공간을 고려, '`되어요`'는 모두 '`돼요`'로 통일해서 써주세요.

</details>

<details>

<summary><strong>경어를 써도 되는 경우</strong></summary>

특정 상황에서 제한적으로 '`시나요?`, `셨나요?`' 의문형 어미를 쓸 수 있어요.

**⚠️ 사용자의 맥락을 활용해서 질문할 때**

'`시나요?`', '`셨나요?`' 형태의 경어를 활용해서 사용자의 당황스러움을 줄일 수 있어요.

**⚠️ 사용자의 상황을 추정할 때**

토스에 명확한 정보가 없어서 사용자에게 직접 판단하게 해야 할 때 '경어'로 정중하게 질문할 수 있어요.

**⚠️ 사용자의 선의가 필요할 때**

설문조사처럼 사용자의 선의를 기대해야 할 때 경어로 정중하게 질문해요.

</details>

<details>

<summary><strong>부정형 문장을 써도 되는 경우</strong></summary>

사용자에게 명확하게 부정적인 내용을 알려줘야 할 때는 부정형 문장을 써도 좋아요.

**⚠️ 서비스를 정책 상 쓸 수 없을 때**

**부정형 문장**으로 써야

{% code collapsedlinecount="10" %}

```
<ul>
<li>사용자에게 상황을 명확하게 인지시킬 수 있어요.  쓸 수 없는 이유를 함께 안내해주세요.</li>
</ul>
```

{% endcode %}

**⚠️ 일부 기능만 쓸 수 없을 때**

**부정형 문장**으로 써야

{% code collapsedlinecount="10" %}

```
<ul>
<li>사용자가 어떤 기능을 쓸 수 없는지 명확하게 인지 할 수 있어요.</li>
</ul>
```

{% endcode %}

* 사용자 선택의 결과를 명확하게 안내할 수 있어요.

**⚠️ 사용자 안심**

**부정형 문장**으로 써야

{% code collapsedlinecount="10" %}

```
<ul>
<li>'정보 수집 안내' 등의 민감한 상황에서 사용자를 안심하게 할 수 있어요.</li>
</ul>
```

{% endcode %}

</details>

***

### 그래픽

토스에서 제공하는 그래픽 리소스와 올바른 활용 방법을 안내드려요.

{% hint style="info" %}
**그래픽 저작권 안내**

토스의 모든 그래픽 자산과 토스트로 생성한 그래픽은 비바리퍼블리카의 지식재산권이며, 「저작권법」 및 관련 법령에 따라 보호받습니다.

제공된 그래픽은 앱인토스 제휴 환경 내에서의 서비스 운영 및 홍보 목적으로만 사용할 수 있으며, 다른 서비스나 매체에서 복제·수정·배포·전송·공중송신 등으로 활용하는 행위는 금지됩니다.
{% endhint %}

***

**토스에서 제공하는 그래픽 리소스**

**1. 아이콘 & 이모지**

토스에서는 약 7,000개 이상의 아이콘과 이모지 세트를 제공해요. 앱빌더와 피그마에서 디자인을 할 때 아이콘과 이모지 목록을 확인할 수 있어요. 앱빌더는 워크스페이스에서 [앱을 등록한 뒤](https://developers-apps-in-toss.toss.im/guide/operation/console-workspace.md) '디자인' 메뉴에서 시작할 수 있어요. 직접 아이콘을 제작해야 한다면, [앱인토스 아이콘 제작 가이드](https://www.notion.so/21b714bbfde780fb84bac2acfbb4a6b9?pvs=21)를 참고해 기준에 맞게 만들어 주세요.

**\[사용 시 유의사항]**

* 아이콘은 화면에서 24\~40px 크기로 사용해 주세요.
* 아이콘이나 이모지를 두 개 이상 병렬로 조합하는 방식은 지양해요. 한 번에 하나만 사용해 주세요.
* 토스에서 제공하는 그래픽 리소스는 서비스 화면 내 UI 디자인 용도로만 사용할 수 있으며, 앱 로고, 썸네일 등 앱 정보에서 활용할 수 없어요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FCjy0zLN2xg0KwX7Zcrko%2Fimage.png?alt=media&#x26;token=c6bc5b9c-fbd0-4ef2-a68f-57e878f32f3f" alt=""><figcaption></figcaption></figure>

**2. 스마트폰 목업 파일**

스마트폰 목업으로 리소스를 제작할 때는 위 제공된 파일을 그대로 사용해 주세요. 아이콘은 크기별로 제공되니, 임의로 크롭하거나 색상을 보정하거나 형태를 왜곡하지 말아 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FnEhRyDRhLuuxKAJQLWdV%2Fimage.png?alt=media&#x26;token=40cb0f07-cd42-4ea6-894e-14b18b6a5dbf" alt=""><figcaption></figcaption></figure>

<details>

<summary>디자인 업데이트 반영을 위해, 개발 시에도 아래 URL로 넣으시는 것을 권장드려요.</summary>

* **Full**
  * <https://static.toss.im/illusts/mockup-template-250508.png>
* **Large**
  * Top: <https://static.toss.im/illusts/mockup-large-top-0513.png>
  * Bottom: <https://static.toss.im/illusts/mockup-large-bottom-0513.png>
* **Medium**
  * Top: <https://static.toss.im/illusts/mockup-medium-top-0513.png>
  * Bottom: <https://static.toss.im/illusts/mockup-medium-bottom-0513.png>
* **Small**
  * Top: <https://static.toss.im/illusts/mockup-small-top-0513.png>
  * Bottom: <https://static.toss.im/illusts/mockup-small-bottom-0513.png>

</details>

**3. 토스트 (AI 이미지 생성 툴)**

1번에서 제공된 아이콘과 이모지를 바탕으로 3D 이미지를 생성할 수 있어요. 생성한 그래픽은 실제 화면에 사용하기 전에 토스 그래픽 디자인 팀의 사용 승인을 받아야 해요. 승인은 보통 1일 이내에 진행돼요.

**4. 그 외**

3D 그래픽이나 애니메이션은 토스에서 제공한 모듈에 포함된 리소스만 사용할 수 있어요.\
제공 범위는 앞으로 점진적으로 확대할 예정이에요.

***

**그래픽의 올바른 사용법**

**1. 문맥에 맞는 그래픽을 사용해 주세요.**

그래픽은 장식이 아니라, 사용자가 화면의 의미를 더 쉽게 이해하도록 돕는 역할이에요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FDBzQJwQn0Ga7KjXRthvL%2Fimage.png?alt=media&#x26;token=d269c07c-60ef-4aab-8e47-ad13708790ac" alt=""><figcaption></figcaption></figure>

**2. 정보 밀도에 맞는 크기로 사용해 주세요.**

단순한 그래픽은 작게, 디테일이 많은 그래픽은 충분히 크게 사용해 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FlxXS0g7kEr42nC25FD0G%2Fimage.png?alt=media&#x26;token=e73a21a8-9b90-4946-a9b1-3f03773a42dd" alt=""><figcaption></figcaption></figure>

**3. 한 화면에 그래픽을 많이 사용하지 마세요.**

비슷한 크기의 그래픽이 많아질수록 시선이 분산돼요.\
가장 핵심적인 그래픽 하나만 사용하고, 나머지는 보조적인 그래픽이나 아이콘으로 대체해 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2F0cNE5OUtThm74NgkpaLZ%2Fimage.png?alt=media&#x26;token=803a52c5-a56e-452d-9229-e21e77ae70a7" alt=""><figcaption></figcaption></figure>

**4. 핵심 정보를 가리지 않게 배치해 주세요.**

중요한 내용이 아래로 밀려 불필요한 스크롤이 생기지 않도록 크기와 위치를 조정해 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Foq2UE9kUI84qMzbCkH0X%2Fimage.png?alt=media&#x26;token=ac8cd647-27b5-4c87-8b45-048b395dca1a" alt=""><figcaption></figcaption></figure>

**5. 부정적이거나 호소하는 감정 표현은 피해주세요.**

사용자에게 불쾌감을 주거나 애원, 호소처럼 느껴지는 표현은 다크 패턴에 해당해요.\
이런 감정 표현은 사용하지 말아 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FBHeAyD3knrAkdH50qBBN%2Fimage.png?alt=media&#x26;token=16761ab6-454f-47b9-9c8e-1b5785eed347" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FqvO4mQlGBhBgqxpPjcE1%2Fimage.png?alt=media&#x26;token=c2d71bb1-ef98-4a1f-a9b0-90ba19745eb6" alt=""><figcaption></figcaption></figure>

**6. 장식적인 효과나 이펙트는 사용하지 마세요.**

의미 없는 묘사, 파티클, 과한 그라데이션 같은 요소는 화면을 복잡하게 만들고 정보 전달을 방해해요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2F31WV951c3K34u0iKEiNE%2Fimage.png?alt=media&#x26;token=f68acb90-ee9c-48fa-83e2-8ae22932116d" alt=""><figcaption></figcaption></figure>

**7. 상황을 정확히 전달하는 그래픽을 사용해 주세요.**

오류가 아닌 상황에서 느낌표 아이콘을 사용하거나,\
기다릴 필요가 없는데 로딩 애니메이션을 사용하는 경우 사용자가 상황을 오해할 수 있어요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FfkX0414Yrly8IUoH7lwj%2Fimage.png?alt=media&#x26;token=b16de1cb-69ad-4d75-b228-57f6df3f54e3" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FmDxw8bCjjO0puoJnQume%2Fimage.png?alt=media&#x26;token=bc3ad0de-5549-476d-8716-d7a1dba8a1fd" alt=""><figcaption></figcaption></figure>

***

**파트너사에서 직접 그래픽을 제작할 때 유의사항**

**1. 토스 스타일의 일관성을 지켜주세요.**

토스는 단순하고 명료하며 깨끗한 디지털 그래픽 스타일을 지향해요.\
서정적인 화풍, 만화적인 표현, 손그림 느낌은 화면에서 이질적으로 보일 수 있어요.

**토스의 그래픽 스타일 예시**

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Fgc7WGJVu9qUU3HCOzCv7%2Fimage.png?alt=media&#x26;token=158f2477-b066-40a2-bf19-5757e0633ad3" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FKlBQ37Q8hg7pZbdZkAXf%2Fimage.png?alt=media&#x26;token=c4647f81-a045-4bea-aa94-81b0723e5679" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FLYshnC8ID2IBylNzm1SD%2Fimage.png?alt=media&#x26;token=663122cc-d7dd-41ee-a365-c8ff00da660c" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FZE7uNwjLvGav6oiObvEg%2Fimage.png?alt=media&#x26;token=b1ce4209-73ab-482a-82e0-82a9e841c62b" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FHYSIih1iNnsBhCd803ih%2Fimage.png?alt=media&#x26;token=ea269330-b024-4b0e-a9dc-7387db48b2b5" alt=""><figcaption></figcaption></figure>

**2. 고화질의 그래픽을 사용해 주세요.**

그래픽은 선명하고 깨끗한 고화질로 제작해 주세요. 해상도가 낮거나 파티클처럼 자잘한 효과가 많으면 퀄리티가 낮아 보일 수 있어요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FwGTP9NvG1i9SoaQz88EN%2Fimage.png?alt=media&#x26;token=d64917cd-9fb1-43bd-a87c-37d90ea57da1" alt=""><figcaption></figcaption></figure>

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FxwGwp6MD3bsW5HIHKaX1%2Fimage.png?alt=media&#x26;token=3411d56d-dc00-40a1-ba84-e89b6f70bf2c" alt=""><figcaption></figcaption></figure>

**3. 다크 모드와 라이트 모드 모두에서 잘 보여야 해요.**

토스 앱에서 사용하는 그래픽은 다크 모드와 라이트 모드 모두를 고려해야 해요.\
너무 밝거나 너무 어두운 색은 특정 모드에서 잘 보이지 않을 수 있으니, 중간 명도의 색감을 사용해 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FMIbxO287cyRNqZnNXocl%2Fimage.png?alt=media&#x26;token=01491a41-9eee-4d01-bc0a-ef8421fb0b87" alt=""><figcaption></figcaption></figure>

**4. 화면 전체와 어울리게 구성해 주세요.**

그래픽이 텍스트나 CTA 버튼 같은 다른 요소보다 튀지 않도록, 화면 전체의 컬러와 레이아웃 균형을 맞춰 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2FxbvapNIefGYnWuXvNfiL%2Fimage.png?alt=media&#x26;token=1f7ecf65-3db6-48a5-9b6f-cec99f6ec6ff" alt=""><figcaption></figcaption></figure>

**5. 긍정적이고 정돈된 인상을 주세요.**

그래픽은 서비스의 안정감과 신뢰감을 만드는 데 중요한 역할을 해요.\
모노톤이 과도하게 많거나, 뿌옇고 칙칙한 인상은 피하고 밝고 정돈된 느낌으로 디자인해 주세요.

<figure><img src="https://3984554959-files.gitbook.io/~/files/v0/b/gitbook-x-prod.appspot.com/o/spaces%2FGK6CDpIZXnm3aqLRTFjB%2Fuploads%2Fwe2pcDHe4sNaMnwQ3szp%2Fimage.png?alt=media&#x26;token=f649316c-3b02-4416-9931-50169f77905c" alt=""><figcaption></figcaption></figure>

***

### 해상도

이 가이드는 앱인토스 미니앱을 개발할 때 어떤 해상도를 기준으로 화면을 설계하고 최적화하면 좋은지를 안내해요. 권장 기준과 함께, 다양한 디바이스 환경에서도 안정적으로 동작하는 설계 방향을 설명해요.

앱인토스 미니앱은 여러 해상도와 화면 비율의 기기에서 실행돼요. 이 가이드는 이러한 환경 차이로 인한 혼란을 줄이기 위해, 기기마다 대응하는 방식이 아닌 '기준 해상도 중심 설계' 방식을 제안해요.

{% hint style="info" %}
**꼭 확인해 주세요**

하나의 논리 해상도를 기준으로 설계하고 에셋을 1x·2x로 준비하면, 앱인토스 실제 트래픽의 대부분을 안정적으로 커버할 수 있어요.
{% endhint %}

***

**앱인토스 미니앱 풀스크린 설계 기준**

앱인토스의 게임 미니앱은 풀스크린 구현이 필수예요. 풀스크린 환경에서는 다음을 반드시 고려해야 해요.

* 콘텐츠가 화면을 완전히 채워야 해요.
* 웹뷰 여백이나 반투명 영역이 남지 않아야 해요.
* 기기 회전에 따라 비율이 깨지거나 레터박스(검은 여백)가 생기면 안 돼요.
* 노치, 카메라 홀, Dynamic Island는 Safe Area로 처리해야 해요.
* 스케일링으로 인해 에셋 품질이 눈에 띄게 저하되지 않아야 해요.

그래서 해상도는 기기마다 다르게 맞추기보다, 하나의 기준 해상도를 정하고 스케일링으로 대응하는 방식이 중요해요.

***

**해상도를 바라보는 두 가지 기준**

앱인토스 미니앱에서는 해상도를 아래 두 가지로 나누어 생각하는 것을 권장해요.

**① 논리 해상도 (Logical Resolution)**

UI 배치와 좌표 계산, 게임 로직의 기준이 되는 해상도예요.

* 실제 디바이스 픽셀 해상도와는 다른 개념이에요.
* 논리 해상도는 하나만 선택하는 것을 권장해요.
* 모든 디바이스에서 동일한 플레이 감각과 화면 구성을 유지해야 해요.

**② 에셋 해상도 (Asset Resolution)**

이미지, 배경, 캐릭터, UI 리소스의 픽셀 밀도를 의미해요.

* 디바이스별로 에셋을 따로 준비할 필요는 없어요.
* 소수의 해상도 그룹으로 묶어 관리하는 방식이 효율적이에요.

***

**앱인토스 권장 해상도 기준**

**① 논리 해상도 권장 범위**

아래 범위 중 하나를 기준 해상도로 선택해 주세요.

* **세로형 미니앱:** 약 360 × 640 \~ 420 × 740
* **가로형 미니앱:** 약 640 × 360 \~ 740 × 420

이 범위 안에서 하나의 기준 해상도를 정하고, 기기 간 차이는 스케일링으로 대응하는 방식을 권장해요.

**② 에셋 해상도 권장 기준**

에셋은 그룹 단위로 준비하는 것이 좋아요.

* **1x 에셋**: 기본 해상도 대응
* **2x 에셋**: 고해상도 디바이스 대응

그래픽 품질이 특히 중요한 경우에만 3x 에셋을 선택적으로 추가해 주세요.

{% hint style="info" %}
**꼭 확인해 주세요**

대부분의 미니앱은 1x + 2x 구성만으로 충분해요. 에셋 해상도를 과도하게 나누면 메모리 사용량 증가, 로딩 지연, 유지보수 비용 증가로 이어질 수 있어요.
{% endhint %}

***

**데이터 기반 참고 사항**

이 가이드는 **앱인토스 실제 서비스 환경에서 수집된 디바이스 해상도 데이터**를 기반으로 정리했어요.

* 전체 미니앱 트래픽의 약 **70\~80%** 가 가로 약 **800\~900**, 세로 약 **360\~420** 범위의 viewport 해상도에 집중돼 있어요.
* 나머지 트래픽은 다양한 해상도로 분산된 롱테일 형태예요.

그래서 모든 해상도를 개별 대응하기보다, 대표적인 해상도 범위를 기준으로 설계하는 방식이 가장 효율적이에요.

***

**테스트 기기 가이드**

모든 디바이스에서 테스트할 필요는 없어요. 아래 조건을 만족하는 **대표 기기 3\~5종**이면 충분해요.

* 화면 비율이 서로 다른 기기 2\~3종
* Safe Area가 크게 적용되는 기기 1종
* 비교적 작은 화면 크기의 기기 1종

***

**권장하지 않는 방식**

다음과 같은 방식은 피해주세요.

* 디바이스 모델별로 다른 논리 해상도를 사용하는 방식
* 실제 픽셀 해상도를 기준으로 UI나 좌표를 계산하는 방식
* 필요 이상으로 많은 에셋 해상도 그룹을 운영하는 방식
* 해상도마다 다른 UI 레이아웃을 유지하는 방식

이런 접근은 UI 깨짐, 레터박스 발생, 유지보수 비용 증가로 이어질 수 있어요.


---

# Agent Instructions
This documentation is published with GitBook. GitBook is the documentation platform designed so that both humans and AI agents can read, navigate, and reason over technical content effectively. Learn more at gitbook.com.

## Querying This Documentation
If you need additional information that is not directly available in this page, you can query the documentation by asking a question.

Perform an HTTP GET request on the following URL with the `ask` and `goal` query parameters:

```
GET https://developers-apps-in-toss.toss.im/design/consumer-ux-guide.md?ask=<question>&goal=<user_goal>
```

`ask` is the immediate question: it should be specific, self-contained, and written in natural language.
`goal` is what the user is ultimately trying to achieve, the reason they need the answer. Sharing it helps GitBook give you a better, more relevant answer. A goal is most helpful when it describes the outcome the user wants rather than restating the question. For example, with `ask=how do I create an API token`, a goal like `automate deployments from our CI pipeline` lets GitBook tailor the answer to that use case.

The response will contain a direct answer to the question and relevant excerpts and sources from the documentation.

Use this mechanism when the answer is not explicitly present in the current page, you need clarification or additional context, or you want to retrieve related documentation sections.