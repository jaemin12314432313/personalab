# Windows 팀원용 Cloud Storage 자동 저장 가이드

등록한 PC에서 새 행동 테스트(Act)를 완료하면 행동 기록이 있는 회차마다 이벤트 JSONL과 행동 기록 CSV가 팀의 서울 버킷에 저장됩니다. 앱을 열기만 하거나 이전 결과를 조회하면 새 파일이 생기지 않습니다. 취소·실패한 회차와 등록 전의 기존 결과는 자동으로 전송되지 않습니다. CSV에는 화면과 대상, 행동 이유, 이탈 사유 코드가 포함되므로 민감한 정보가 포함된 화면은 테스트하지 마세요.

## 1. PC 등록하기 (최초 한 번)

1. 앱을 실행하는 Windows 계정으로 압축을 푼 폴더를 엽니다. 이 문서와 `Register-UploadDevice.ps1`이 같은 폴더에 있어야 합니다.
2. 그 폴더에서 PowerShell을 열어 다음 명령을 실행합니다.

   ```powershell
   powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\Register-UploadDevice.ps1 -Check
   ```

3. 결과를 확인합니다. 점검 요청에는 행동 기록이 없으며 파일도 저장되지 않습니다.
   - `REGISTERED` — 이미 등록된 PC입니다. 해시를 다시 전달할 필요가 없습니다.
   - `REGISTRATION_REQUIRED` — 출력된 **64자리 해시만** 팀 관리자에게 전달합니다. 인증키 원문과 XML 파일은 공유하지 마세요.
   - `CHECK_UNAVAILABLE` — 네트워크를 확인하고 같은 명령을 다시 실행합니다.
4. 최초 등록 후 같은 명령으로 `REGISTERED`를 확인하고 앱 백엔드를 재시작합니다. 팀원 PC에는 Google Cloud SDK가 필요하지 않습니다.

### 합성 프로필을 함께 저장하려면 최초 한 번 설정

팀 스토리지에 나이, 성별, 지역, 직업군, 직업, 학력, 디지털 숙련도, 성향, 행동 특성을 공유하려는 경우 저장소 루트의 로컬 `.env`에 아래 한 줄을 추가합니다. 같은 키가 있다면 해당 줄만 수정하세요. 기존 기기 인증은 그대로 사용할 수 있습니다.

```dotenv
PERSONALAB_UPLOAD_SYNTHETIC_PROFILES=1
```

프로필 공유를 끄려면 값을 `0`으로 설정합니다. 기본값은 꺼짐입니다. 실행기 환경 변수가 `.env`보다 우선합니다. 업데이트 후 백엔드를 재시작하고 `Collector enabled`와 `Synthetic profile columns: enabled`를 각각 확인하세요. 기기 키, `.env`, 실행 결과는 GitHub에 올리지 마세요.

## 2. 첫 저장 확인하기

1. 백엔드 로그에서 `Collector enabled`를 확인합니다. 이 메시지는 전송 기능이 켜졌다는 뜻입니다.
2. 화면 이름과 클릭 대상 문구도 전송되므로 민감한 정보가 없는 화면으로 새 행동 테스트를 한 번 완료합니다.
3. 로그에서 `Collector uploaded study-3-run-7`과 `Collector uploaded study-3-run-7-actions`처럼 두 파일의 성공을 각각 확인합니다. CSV와 JSON 원본은 PC에 남습니다.
4. 관리자는 [서울 버킷의 events 폴더](https://console.cloud.google.com/storage/browser/persona-log3-seoul/events?project=personlab-518403)에서 기기 이름과 번호로 파일을 확인합니다. 예를 들어 기기 `pc-02`, 테스트 3, 실행 7의 파일은 `pc-02-s3-r7.jsonl`입니다.

같은 실행의 CSV는 `action_logs/pc-02-s3-r7.csv`로 저장됩니다. 두 파일은 업로드 한도에 따로 집계됩니다.

BigQuery에서 같은 행동을 두 번 세지 않도록 목적에 맞는 외부 테이블 하나를 선택합니다. 요소 ID는 `personalab.events`, 행동 이유는 `personalab.action_logs`에서 확인합니다. CSV에 추가된 `device_id, study_id, run_id, row_index` 조합이 한 행을 구분합니다. 표시용 페르소나 ID와 행동 순서는 반복될 수 있습니다.

```sql
SELECT row_index, user_id, persona_id, persona_key, screen_name, action, target, reason, drop_reason
FROM `personlab-518403.personalab.action_logs`
WHERE device_id = 'pc-02' AND study_id = 3 AND run_id = 7
ORDER BY row_index
```

### 참여자 구분

새 버전에서 생성된 파일은 두 테이블 모두 `user_id`가 실행별 참여자 ID입니다. 예를 들어 로컬의 `s3-r7-25` 앞에 수집기가 인증된 기기 이름을 붙여 `pc-02-s3-r7-25`로 저장합니다. 합성 프로필을 함께 보낼 때는 뒤에 실행 구분값도 붙습니다. 같은 실행에서 참여자 수는 `COUNT(DISTINCT user_id)`로 집계합니다.

`persona_id`는 화면에 표시되는 이름(예: P001)이고, `persona_key`는 패널 키와 표시 ID를 결합한 값입니다. 패널 정보가 없으면 키는 비어 있습니다. 이전 형식은 `persona_id`가 NULL이고 `user_id`에 표시 이름이 들어 있으므로 참여자 수 집계에서 구분하세요.

### 행동 기록에 합성 페르소나 정보 포함 (선택)

팀 공유에 동의한 PC에서 백엔드 환경 변수 `PERSONALAB_UPLOAD_SYNTHETIC_PROFILES=1`을 설정하면, 패널 키가 있는 합성 페르소나의 나이·성별·지역·직업군·직업·학력·디지털 숙련도·성향·행동 특성이 팀 스토리지의 행동 CSV 각 행에 추가됩니다. 접근 권한이 있는 팀원이 조회할 수 있습니다. 이름, 카드 전문, 테스트 사진, 로그인 정보는 프로필 열에 포함하지 않습니다.

기능을 켜고 합성 프로필을 전송하는 경우 두 파일의 이름과 클라우드 `user_id` 끝에 같은 실행 구분값이 붙습니다. DB 초기화로 번호가 반복돼도 실행을 구별할 수 있습니다. 기존 파일명은 유지됩니다. 프로필을 보내지 않은 이전 회차의 추가 열은 NULL입니다. 로컬의 원래 CSV는 그대로 유지합니다.

```sql
SELECT DISTINCT user_id, persona_key, age, gender, region, job_group, occupation,
       education_level, digital_skill, personality_traits, behavior_traits
FROM `personlab-518403.personalab.action_logs`
WHERE user_id = '조회할 user_id 전체 값';
```

같은 실행에서는 `user_id`로 행동과 이벤트를 연결합니다. 회차 간에는 `persona_key`로 같은 패널의 카드를 찾고, 저장한 속성에 차이가 있는지 비교합니다. 이 열에는 전체 실행 설정이 포함되지 않습니다.

## 3. 저장되지 않을 때

| 백엔드 로그 또는 파일 표시 | 확인할 내용 |
|---|---|
| `Local export only` | PC 등록에 사용한 Windows 계정과 앱 실행 계정이 같은지 확인하고 백엔드를 재시작합니다. |
| `HTTP 401` | 관리자에게 기기 해시 등록 여부를 확인합니다. |
| `Collector offline` 또는 `.pending` | 백엔드를 켜 두면 약 60초 간격으로 다시 시도합니다. 재시작해도 대기 중인 파일은 유지됩니다. |
| `.http-409` | 같은 이름의 파일이 이미 있습니다. 관리자에게 기존 파일 확인을 요청합니다. |
| `.http-413` 또는 `.http-422` | 한 회차의 전송 용량(8 MiB), 이벤트 수(2만 건) 또는 데이터 형식을 확인해야 합니다. 관리자에게 오류 번호와 회차를 전달합니다. |

대기 파일은 기본적으로 `exports/.upload`에 있습니다. 저장 경로를 따로 지정했다면 해당 폴더 아래의 `.upload`를 확인하세요. `.http-숫자` 파일은 자동 재시도가 멈춘 상태이므로 확인 전까지 보관하세요.
