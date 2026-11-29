/** 숫자 덩어리: 금액(24,000,000) · 날짜(2025-11-03) · 기간(2023-11 ~ 2024-08) · 시각(14:05) · 건수 */
const NUMBER = /(\d[\d,.:~\- ]*\d|\d)/g

type Props = {
  text: string
  /** 숫자를 고정폭으로 찍는다. 문장 속에서는 끄고 줄바꿈 방지만 쓴다 */
  mono?: boolean
}

/** 글 속의 숫자만 골라 줄바꿈되지 않게 묶고, 필요하면 고정폭으로 찍는다.
 *  값 전체를 고정폭으로 하면 한글 사이가 벌어지므로 숫자만 처리한다. */
export function NumText({ text, mono = true }: Props) {
  return (
    <>
      {text.split(NUMBER).map((part, i) =>
        i % 2 === 1 ? (
          <span key={i} className={`whitespace-nowrap ${mono ? 'font-mono' : ''}`}>
            {part}
          </span>
        ) : (
          part
        ),
      )}
    </>
  )
}
