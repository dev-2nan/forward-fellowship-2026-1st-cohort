import type { ButtonHTMLAttributes, ReactNode } from 'react'
import { buttonClass, type ButtonVariant } from './buttonClass'

type Props = ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant
  icon?: ReactNode
  /** 글자 뒤에 붙는 아이콘. 주요 버튼의 화살표처럼 "다음으로"를 뜻할 때 쓴다 */
  trailingIcon?: ReactNode
}

/** 버튼. 판정을 확정하는 버튼(승인·확정·반려)은 만들지 않는다. 값 승인은 CandidatePicker 안에서만 쓴다. */
export function Button({ variant = 'secondary', icon, trailingIcon, className = '', children, type = 'button', ...rest }: Props) {
  return (
    <button type={type} className={buttonClass(variant, className)} {...rest}>
      {icon}
      {children}
      {trailingIcon}
    </button>
  )
}
