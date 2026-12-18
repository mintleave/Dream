// Copyright Epic Games, Inc. All Rights Reserved.

#include "DreamMaterialTools.h"

#include "Materials/Material.h"
#include "Materials/MaterialExpression.h"
#include "SceneTypes.h"

bool UDreamMaterialTools::ConnectWorldPositionOffset(UMaterial* Material, UMaterialExpression* Expression, int32 OutputIndex)
{
#if WITH_EDITOR
	if (Material == nullptr || Expression == nullptr)
	{
		return false;
	}
	FExpressionInput* Input = Material->GetExpressionInputForProperty(MP_WorldPositionOffset);
	if (Input == nullptr)
	{
		return false;
	}
	Input->Connect(OutputIndex, Expression);
	return true;
#else
	return false;
#endif
}
