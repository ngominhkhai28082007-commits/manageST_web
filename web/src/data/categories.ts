import type { CategoryRule, DomainCategory, Policy } from './types.ts'

/** 6 nhóm tên miền theo đề F2.4, theo thứ tự hiện trên màn hình. Khóa giống cột `nhom` của bảng phân loại. */
export const CATEGORY_ORDER: DomainCategory[] = ['giao_duc', 'giai_tri', 'tro_choi', 'mang_xa_hoi', 'khong_phu_hop_lua_tuoi', 'chua_phan_loai']

export const CATEGORY_LABEL: Record<DomainCategory, string> = {
  giao_duc: 'Giáo dục',
  giai_tri: 'Giải trí',
  mang_xa_hoi: 'Mạng xã hội',
  tro_choi: 'Trò chơi',
  khong_phu_hop_lua_tuoi: 'Không phù hợp lứa tuổi',
  chua_phan_loai: 'Chưa phân loại',
}

export const CATEGORY_HINT: Record<DomainCategory, string> = {
  giao_duc: 'Trường học, từ điển, bài giảng',
  giai_tri: 'Video, phim, nhạc',
  mang_xa_hoi: 'Mạng xã hội, nhắn tin',
  tro_choi: 'Trang và cửa hàng trò chơi',
  khong_phu_hop_lua_tuoi: 'Nội dung người lớn, cờ bạc',
  chua_phan_loai: 'Mọi trang không có trong bảng',
}

/** Mặc định cho trẻ 6–11 tuổi, giống máy chủ (ogk_server.categories.DEFAULT_RULES). */
export const DEFAULT_CATEGORY_RULES: Record<DomainCategory, CategoryRule> = {
  giao_duc: 'allow',
  giai_tri: 'allow',
  mang_xa_hoi: 'block',
  tro_choi: 'allow',
  khong_phu_hop_lua_tuoi: 'block',
  chua_phan_loai: 'allow',
}

/**
 * Nhóm của một tên miền: mục khớp dài nhất trong bảng (chính nó, rồi bỏ dần nhãn bên trái), không khớp thì "chưa phân loại".
 * Cùng thuật toán với máy chủ và agent, nên "scholar.google.com" là giáo dục dù "google.com" chưa phân loại.
 */
export function categoryOf(domain: string, table: Record<string, DomainCategory>): DomainCategory {
  const labels = domain.split('.')
  for (let i = 0; i < labels.length; i++) {
    const found = table[labels.slice(i).join('.')]
    if (found) return found
  }
  return 'chua_phan_loai'
}

/**
 * Phụ huynh duyệt cho mở một trang (giống máy chủ, policy_service.open_site). "Chặn danh sách": bỏ khỏi danh sách chặn, và nếu nhóm
 * của nó đang bị chặn thì thêm vào ngoại lệ "luôn cho phép" (chỉ mở đúng trang đó, không mở cả nhóm). "Chỉ cho phép": thêm vào danh sách.
 */
export function openSite(policy: Policy, table: Record<string, DomainCategory>, domain: string): Policy {
  if (policy.domainMode === 'allowlist') {
    return policy.domains.includes(domain) ? policy : { ...policy, domains: [...policy.domains, domain] }
  }
  const domains = policy.domains.filter((d) => d !== domain)
  const blockedGroup = policy.categoryRules[categoryOf(domain, table)] === 'block'
  const allowDomains = blockedGroup && !policy.allowDomains.includes(domain) ? [...policy.allowDomains, domain] : policy.allowDomains
  return { ...policy, domains, allowDomains }
}

/** Số mục của từng nhóm trong bảng. "Chưa phân loại" còn gồm mọi trang không có trong bảng. */
export function countByCategory(table: Record<string, DomainCategory>): Record<DomainCategory, number> {
  const counts = Object.fromEntries(CATEGORY_ORDER.map((c) => [c, 0])) as Record<DomainCategory, number>
  for (const category of Object.values(table)) counts[category] += 1
  return counts
}

/**
 * Một phần nhỏ của bảng phân loại, cho bản bấm thử (không có máy chủ). Bản thật lấy đủ 211 mục từ máy chủ,
 * đọc từ docs/du-lieu-kiem-thu/phan-loai-ten-mien.csv.
 */
export const DEMO_DOMAIN_CATEGORIES: Record<string, DomainCategory> = {
  'khanacademy.org': 'giao_duc',
  'wikipedia.org': 'giao_duc',
  'olm.vn': 'giao_duc',
  'scratch.mit.edu': 'giao_duc',
  'scholar.google.com': 'giao_duc',
  'youtube.com': 'giai_tri',
  'netflix.com': 'giai_tri',
  'zingmp3.vn': 'giai_tri',
  'roblox.com': 'tro_choi',
  'minecraft.net': 'tro_choi',
  'poki.com': 'tro_choi',
  'facebook.com': 'mang_xa_hoi',
  'tiktok.com': 'mang_xa_hoi',
  'instagram.com': 'mang_xa_hoi',
  'nhom5-mau-01.example': 'khong_phu_hop_lua_tuoi',
  'nhom5-mau-02.example': 'khong_phu_hop_lua_tuoi',
  'google.com': 'chua_phan_loai',
  'vnexpress.net': 'chua_phan_loai',
}
