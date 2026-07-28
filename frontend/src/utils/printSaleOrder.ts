import type { SalesOrder } from '@/types'

export interface PrintOptions {
  project_name?: string
  delivery_address?: string
  delivery_person?: string
  receiver_person?: string
}

/** 将数字转换为中文大写金额 */
function toChineseAmount(n: number): string {
  const digits = ['零', '壹', '贰', '叁', '肆', '伍', '陆', '柒', '捌', '玖']
  const units = ['', '拾', '佰', '仟', '万', '拾', '佰', '仟', '亿']
  if (n === 0) return '零元整'
  let str = ''
  const intPart = Math.floor(n)
  const decPart = Math.round((n - intPart) * 100)
  let intStr = intPart.toString()
  const len = intStr.length
  for (let i = 0; i < len; i++) {
    const d = parseInt(intStr[i])
    const u = units[len - 1 - i]
    if (d === 0) {
      if (i < len - 1 && parseInt(intStr[i + 1]) !== 0) str += '零'
    } else {
      str += digits[d] + u
    }
  }
  str += '元'
  if (decPart === 0) {
    str += '整'
  } else {
    const jiao = Math.floor(decPart / 10)
    const fen = decPart % 10
    if (jiao > 0) str += digits[jiao] + '角'
    if (fen > 0) str += digits[fen] + '分'
  }
  return str
}

/** 打印销售单 */
export function printSaleOrder(order: SalesOrder, opts: PrintOptions = {}) {
  const { order_no, customer_name, customer_address, customer_phone, order_date, total_amount, processing_fee, remark, items } = order
  const { project_name, delivery_address, delivery_person, receiver_person } = opts
  const fee = processing_fee || 0
  const grandTotal = (total_amount || 0)
  const subTotal = grandTotal - fee

  const itemRows = (items || []).map((it, idx) => `
    <tr>
      <td>${idx + 1}</td>
      <td>${it.item_category || ''}</td>
      <td class="left">${it.item_name || ''}</td>
      <td class="left">${it.item_spec || ''}</td>
      <td>${it.item_material || ''}</td>
      <td>${it.item_standard || ''}</td>
      <td>${it.quantity ?? ''}</td>
      <td>${it.unit || ''}</td>
      <td class="right">${it.total_weight?.toLocaleString(undefined, { minimumFractionDigits: 3, maximumFractionDigits: 3 }) ?? ''}</td>
      <td class="right">${it.taxed_unit_price?.toFixed(2) ?? ''}</td>
      <td class="right">${it.taxed_amount?.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 }) ?? ''}</td>
      <td>${it.remark || ''}</td>
    </tr>`).join('')

  const addressLine = [customer_address, customer_phone].filter(Boolean).join('  ')

  const html = `<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>销售单打印</title>
<style>
  @page { size: A4 landscape; margin: 12mm; }
  body { font-family: "SimSun", serif; margin: 0; padding: 20px; display: flex; justify-content: center; background: #fff; }
  .page { width: 277mm; background: #fff; padding: 6mm 10mm; }
  h1 { text-align: center; font-size: 22pt; margin: 0 0 2px 0; letter-spacing: 6px; font-weight: bold; }
  h2 { text-align: center; font-size: 20pt; margin: 0 0 4px 0; font-weight: bold; letter-spacing: 16px; }
  table { width: 100%; border-collapse: collapse; font-size: 9.5pt; }
  td, th { border: 1px solid #000; padding: 3px 5px; text-align: center; }
  table { border: 1px solid #000; }
  .label { text-align: left; font-weight: bold; background: #f9f9f9; }
  .left { text-align: left; }
  .right { text-align: right; }
</style>
</head>
<body>
<div class="page">
  <h1>上海强恕实业有限公司</h1>
  <h2>销 售 单</h2>

  <table>
    <tr>
      <td colspan="6" class="left">送货日期：${order_date}</td>
      <td colspan="6" class="right">NO:${order_no}</td>
    </tr>

    <tr>
      <td class="label" style="writing-mode:vertical-lr;letter-spacing:4px;font-size:11pt;width:20px;" rowspan="2">购<br>货<br>单<br>位</td>
      <td class="label" colspan="2">单位名称：</td>
      <td colspan="3" class="left">${customer_name || ''}</td>
      <td class="label" colspan="2">项目名称：</td>
      <td colspan="4" class="left">${project_name || ''}</td>
    </tr>
    <tr>
      <td class="label" colspan="2">地址电话：</td>
      <td colspan="3" class="left">${addressLine}</td>
      <td class="label" colspan="2">送达地址：</td>
      <td colspan="4" class="left">${delivery_address || ''}</td>
    </tr>

    <tr style="background:#f0f0f0;font-weight:bold;">
      <th>序号</th>
      <th>类别</th>
      <th>品名</th>
      <th>规格型号</th>
      <th>材质</th>
      <th>标准</th>
      <th>数量</th>
      <th>单位</th>
      <th>总重量(kg)</th>
      <th>含税单价(元/kg)</th>
      <th>含税金额(元)</th>
      <th>备注</th>
    </tr>

    ${itemRows || '<tr><td colspan="12">&nbsp;</td></tr>'}

    <tr>
      <td class="left" colspan="4" style="font-weight:bold;">加工费：¥${fee.toFixed(2)}</td>
      <td colspan="4" style="font-weight:bold;">含税总金额（含加工费）</td>
      <td colspan="4" class="right" style="font-size:11pt;font-weight:bold;">¥${grandTotal.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}</td>
    </tr>

    <tr style="font-weight:bold;background:#f9f9f9;">
      <td class="left" colspan="12" style="font-size:11pt;">合计：${toChineseAmount(grandTotal)}</td>
    </tr>

    <tr>
      <td class="label">备注：</td>
      <td class="left" colspan="11">${remark || ''}</td>
    </tr>

    <tr>
      <td class="label" style="vertical-align:top;line-height:1.8;">销售<br>地址</td>
      <td colspan="4" class="left" style="vertical-align:top;line-height:1.7;">
        1.上海市闵行区虹梅南路4999弄25号楼<br>
        2.电话：021-54392005<br>
        3.传真：021-54392001
      </td>
      <td class="label" style="vertical-align:top;line-height:1.8;">提单<br>说明</td>
      <td colspan="6" class="left" style="vertical-align:top;line-height:1.7;">
        1.本单为交易时使用，购方对以上单价、规格、数量及付款方式确认无误后签字认可后在签收时当面点清货物。<br>
        2.有质量异议，应与一周内提出检测报告，逾期概不负责。
      </td>
    </tr>

    <tr style="height:32px;">
      <td colspan="6" class="left">送货单位及经手人：${delivery_person || ''}</td>
      <td colspan="6" class="left">收货单位及经手人：${receiver_person || ''}</td>
    </tr>
  </table>
</div>
<script>
  window.onload = function() { window.print(); window.close(); };
<\/script>
</body>
</html>`

  const win = window.open('', '_blank')
  if (win) {
    win.document.write(html)
    win.document.close()
  }
}
