import os
def create_plan(state):
  pass

def evaluate_budget(state):

  budget = state["user_requirements"]["budget"]
  estitimated_cost = state["estimated_cost"]
  if budget == None:
    return {
      "passed": False,
      "reason": "没有指定预算",
      "constraint": "budget",
      "suggestion": "先获取用户的预算"
    }

  if estitimated_cost == None:
    return {
      "passed": False,
      "reason": "没有计算出费用",
      "constraint": "预算",
      "suggestion": "先根据生成的行程计算出费用"
    }
  
  if state["estimated_cost"] > state["user_requirements"]["budget"]:
    exceeded_amount = estitimated_cost -budget
    return {
      "passed": False,
      "reason": f"超出预算 {state['estimated_cost']-state['user_requirements']['budget']} 元",
      "constraint": "budget",
      "suggestion": "降低预计费用"
    }
  return {
      "passed": True,
      "reason": "符合预算",
      "constraint": None,
      "suggestion": None
  }

def revise_plan(state):
  state["estimated_cost"] -= 500
  state["retry_count"] += 1
  state["status"] ="revising"
  print(state)
  return state

state = {
    
    # 用户旅行需求
    # 当前行程方案
    # 预计费用
    # 评估结果
    # 重试次数
    # 最终状态
    "user_requirements":{
      "destination": "成都",
      "days": 4,
      "travelers": 2,
      "budget": 6000,
      "preferences": ["美食", "历史"],
      "pace": "轻松"
    },
    "weather":None,
    "travel_plan": None,
    "estimated_cost":None,
    "evaluation_result": {
      "passed": None,
      "reason": None,
      "constraint":None,
      "suggestion":None
    },
    
    
    "retry_count": 0,
    "max_retries": 3,

    "status": "pending",
    "failure_reason": None,
}

state["estimated_cost"] = 6300
while state["retry_count"] < state["max_retries"]:
  evaluation = evaluate_budget(state)
  state["evaluation_result"] = evaluation

  print(f"第 {state['retry_count'] + 1} 次检查: {evaluation}")

  if evaluation["passed"]:
    state["status"] = "success"
    break
  state = revise_plan(state)
else:
  state["status"] = "failed"
  state["failure_reason"] = "达到最大重试次数后，预算仍未通过"

  
print(f"最终状态: {state}")




