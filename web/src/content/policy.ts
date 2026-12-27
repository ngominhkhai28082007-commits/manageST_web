// Nội dung đồng thuận dùng chung cho mọi nơi cần nói "app thu thập gì" (Quy định 4):
// bước Đồng thuận của phụ huynh khi thêm thiết bị, màn đồng thuận trên máy trẻ, và màn Chính sách.
// Để một chỗ duy nhất thì ba nơi không thể nói khác nhau về cùng một chuyện.

/** Số ngày dữ liệu dùng máy được giữ trước khi tự xóa. */
export const RETENTION_DAYS = 90

export type CollectedItem = {
  /** Cách nói với phụ huynh. */
  name: string
  /** Dùng để làm gì. */
  purpose: string
  /** Cách nói với trẻ ("Bố mẹ sẽ thấy ..."). */
  forChild: string
}

export const COLLECTED: CollectedItem[] = [
  { name: 'Thời gian dùng máy', purpose: 'Tính quota còn lại', forChild: 'Thời gian bạn dùng máy' },
  { name: 'Tên ứng dụng đang mở', purpose: 'Giới hạn theo ứng dụng', forChild: 'Tên ứng dụng bạn đang mở' },
  { name: 'Tên miền đã truy cập', purpose: 'Chặn tên miền trong danh sách; báo cáo thời gian trên từng trang', forChild: 'Tên các trang web bạn vào và khoảng bao lâu (không có nội dung)' },
  { name: 'Yêu cầu xin thêm giờ', purpose: 'Phụ huynh duyệt thời gian thêm', forChild: 'Yêu cầu xin thêm giờ của bạn' },
  { name: 'Các lần giờ máy bị chỉnh', purpose: 'Giữ quota đúng khi đồng hồ bị đổi', forChild: 'Những lần giờ trên máy bị chỉnh' },
  { name: 'Số lần bị chặn', purpose: 'Biết quy tắc có hợp lý không', forChild: 'Số lần bạn bị chặn (mở ứng dụng bị chặn, máy bị khóa)' },
]

export const COLLECTED_NOTE = 'Chỉ ghi tên miền, không ghi nội dung trang web.'

export type NotCollectedItem = { name: string; forChild: string }

export const NOT_COLLECTED: NotCollectedItem[] = [
  { name: 'Nội dung tin nhắn', forChild: 'Tin nhắn của bạn' },
  { name: 'Phím bạn gõ', forChild: 'Phím bạn gõ' },
  { name: 'Ảnh chụp màn hình', forChild: 'Ảnh chụp màn hình' },
  { name: 'Camera và micro', forChild: 'Camera và micro' },
  { name: 'Mật khẩu', forChild: 'Mật khẩu' },
]

/** Phiên bản chính sách mà hai bên đã đồng ý. Đổi nội dung ở đây thì phải tăng số bản. */
export const POLICY_VERSION = '1.2'
export const POLICY_UPDATED = '21/11/2026'

// ---- Cách nói với phụ huynh ----

export const WHO_SEES = [
  'Phụ huynh và trẻ xem cùng một nguồn dữ liệu: dashboard của phụ huynh và Màn hình minh bạch trên máy của trẻ.',
  'Không bán, không chia sẻ cho bên thứ ba.',
]

export const STORAGE_LINES = [
  'Lưu trên máy chủ của gia đình (mạng LAN hoặc VPS).',
  'Truyền giữa các máy qua HTTPS (TLS 1.2 trở lên).',
  `Dữ liệu lưu ${RETENTION_DAYS} ngày, sau đó tự xóa.`,
  'Phụ huynh có thể xóa toàn bộ dữ liệu của con bất cứ lúc nào. Việc này được ghi vào nhật ký truy cập và trẻ thấy trong Màn hình minh bạch.',
]

export const CHILD_RIGHTS_FOR_PARENT = [
  'Luôn thấy app đang chạy (biểu tượng ở khay hệ thống).',
  'Xem đúng những dữ liệu phụ huynh xem, trong Màn hình minh bạch.',
  'Gửi yêu cầu thu hồi đồng thuận, hoặc tự gỡ app bất cứ lúc nào.',
]

export const STOP_FOR_PARENT = [
  'Phụ huynh: thu hồi hoặc gỡ thiết bị trực tiếp, hoặc nhập mật khẩu ngay trên máy của trẻ để gỡ app. Việc gỡ được ghi nhật ký.',
  'Trẻ: gửi yêu cầu thu hồi (phụ huynh không từ chối được), hoặc tự gỡ app.',
  `Khi thu hồi hoặc gỡ: ngừng ghi ngay, dữ liệu cũ tự xóa sau tối đa ${RETENTION_DAYS} ngày.`,
]

// ---- Cách nói với trẻ ----

export const CHILD_RIGHTS_FOR_CHILD = [
  'Luôn thấy biểu tượng đồng hồ của app trên màn hình.',
  'Xem lại đúng những gì bố mẹ xem, trong Màn hình minh bạch.',
  'Gửi yêu cầu thu hồi đồng thuận, hoặc tự gỡ app bất cứ lúc nào.',
  `Dữ liệu về bạn chỉ lưu ${RETENTION_DAYS} ngày rồi tự xóa. Nếu bố mẹ xóa dữ liệu của bạn, bạn sẽ thấy trong Màn hình minh bạch.`,
]

export const STOP_FOR_CHILD = [
  'Gửi yêu cầu thu hồi để bố mẹ xác nhận, hoặc tự gỡ app (không cần mật khẩu). Bố mẹ sẽ được báo.',
  'Bố mẹ cũng gỡ được app trên máy này bằng mật khẩu của bố mẹ. Việc đó hiện trong Màn hình minh bạch.',
  `Sau khi gỡ hoặc thu hồi: ngừng ghi ngay, dữ liệu cũ tự xóa sau tối đa ${RETENTION_DAYS} ngày.`,
]
