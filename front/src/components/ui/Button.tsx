import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { buttonClass, type ButtonSize, type ButtonVariant } from './buttonClass'

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant
  size?: ButtonSize
  icon?: ReactNode
  /** 글자 뒤에 붙는 아이콘. 주요 버튼의 화살표처럼 "다음으로"를 뜻할 때 쓴다 */
  trailingIcon?: ReactNode
}

/** 버튼. 사람이 판정을 정하는 자리는 4단계 FinalDecisionDialog 하나뿐이다(요구별 판정을 바꾸는 버튼은 만들지 않는다, AGENTS.md 규칙 7). */
export function Button({ variant = 'secondary', size = 'md', icon, trailingIcon, className = '', children, type = 'button', ...rest }: Props) {
  return (
    <button type={type} className={buttonClass(variant, className, size)} {...rest}>
      {icon}
      {children}
      {trailingIcon}
    </button>
  )
}
