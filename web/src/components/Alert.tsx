interface AlertProps {
  variant: 'error' | 'success' | 'info'
  children: React.ReactNode
}

const styles: Record<AlertProps['variant'], string> = {
  error: 'border-[#9F2D20]/30 bg-[#9F2D20]/8 text-[#7B1F15]',
  success: 'border-[#255F44]/30 bg-[#255F44]/8 text-[#1B4732]',
  info: 'border-[#DDD7CE] bg-[#FFFFFF] text-[#1A1A18]',
}

export function Alert({ variant, children }: AlertProps) {
  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className={`rounded-md border px-4 py-3 text-sm leading-relaxed ${styles[variant]}`}
    >
      {children}
    </div>
  )
}
