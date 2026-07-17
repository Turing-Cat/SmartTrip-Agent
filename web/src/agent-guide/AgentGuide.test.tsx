import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it } from 'vitest'
import { AgentGuide } from './AgentGuide'

afterEach(cleanup)

describe('AgentGuide', () => {
  it('explains the product boundary, real graph, rationale, and current limitations', () => {
    render(<AgentGuide />)

    expect(screen.getByRole('heading', { name: '它先规划，再证明这份计划站得住。' })).toBeInTheDocument()
    expect(screen.getByText('不负责订票、付款或导航')).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'LangGraph 怎样处理一次请求？' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /01 标准化需求/ })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /09 汇总结果/ })).toBeInTheDocument()
    expect(screen.getByText('最多修订 3 次')).toBeInTheDocument()
    expect(screen.getByRole('note')).toHaveTextContent('不是当前请求的实时运行轨迹')
    expect(screen.getByText('预算 > 0、检查失败且修订 < 3 次？')).toBeInTheDocument()
    expect(screen.getByText('可修订失败且修订 < 3 次？')).toBeInTheDocument()
    expect(screen.getByText(/存在不可修订的阻塞失败/)).toHaveTextContent('planning_failure')
    expect(screen.getByRole('heading', { name: '为什么这样设计？' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: '当前设计还缺什么？' })).toBeInTheDocument()
    expect(screen.getByText('RAG 尚未进入在线规划链路')).toBeInTheDocument()
  })

  it('shows the selected node state contract', async () => {
    const user = userEvent.setup()
    render(<AgentGuide />)

    await user.click(screen.getByRole('button', { name: /07 复核关键路线/ }))

    expect(screen.getByRole('heading', { name: '复核关键路线' })).toBeInTheDocument()
    expect(screen.getByText('route_tool · check_plan · requirement · checks')).toBeInTheDocument()
    expect(screen.getByText('checks?（有路线结论时追加）')).toBeInTheDocument()
  })
})
